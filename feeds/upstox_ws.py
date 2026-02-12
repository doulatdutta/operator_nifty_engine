"""
Upstox WebSocket client for real-time market data
Uses the official upstox-python-sdk MarketDataStreamerV3
"""

import logging
import time
import threading
from config import upstox_config
from feeds.feed_router import route_tick
from core.state_manager import update_state

logger = logging.getLogger(__name__)

# Import SDK classes
try:
    import upstox_client
    from upstox_client.feeder import MarketDataStreamerV3
except ImportError:
    upstox_client = None
    MarketDataStreamerV3 = None
    logger.error("upstox-python-sdk not installed. Run: pip install upstox-python-sdk")


class UpstoxWebSocket:
    """WebSocket client using official Upstox SDK"""

    def __init__(self, symbols):
        self.symbols = symbols
        self.streamer = None
        self.is_connected = False
        self.reconnect_delay = upstox_config.WS_RECONNECT_DELAY

    def connect(self):
        """Establish WebSocket connection via SDK"""
        if MarketDataStreamerV3 is None:
            logger.error("Cannot connect: upstox-python-sdk not available")
            update_state('system', {'status': 'ERROR'})
            return

        try:
            # Configure SDK API client with access token
            configuration = upstox_client.Configuration()
            configuration.access_token = upstox_config.ACCESS_TOKEN
            api_client = upstox_client.ApiClient(configuration)

            # Create streamer with initial symbols and mode
            mode = upstox_config.SUBSCRIPTION_MODE  # "ltpc", "full", "option_greeks", "full_d30"
            self.streamer = MarketDataStreamerV3(
                api_client=api_client,
                instrumentKeys=self.symbols,
                mode=mode
            )

            # Register event handlers
            self.streamer.on("open", self._on_open)
            self.streamer.on("message", self._on_message)
            self.streamer.on("error", self._on_error)
            self.streamer.on("close", self._on_close)

            # Enable auto-reconnect
            self.streamer.auto_reconnect(enable=True, interval=self.reconnect_delay, retry_count=10)

            # Connect (runs in background thread internally)
            self.streamer.connect()

            logger.info("WebSocket connection initiated via SDK")
            update_state('system', {'status': 'CONNECTING'})

        except Exception as e:
            logger.error(f"WebSocket connection error: {e}")
            update_state('system', {'status': 'ERROR'})

    def _on_open(self):
        """Callback when WebSocket connection opens"""
        logger.info("WebSocket connected")
        self.is_connected = True
        update_state('system', {'status': 'CONNECTED'})

    def _on_message(self, data_dict):
        """
        Callback when decoded message received from SDK.

        The SDK decodes protobuf and calls json_format.MessageToDict(),
        so data_dict is already a Python dict like:
        {
            "type": "live_feed",
            "feeds": {
                "NSE_INDEX|Nifty 50": {
                    "ff": {  # or "ltpc" depending on mode
                        "indexFF": {
                            "ltpc": {"ltp": 23456.7, "ltt": "...", "ltq": "...", "cp": 23400.0},
                            "marketOHLC": {"ohlc": [{...}]}
                        }
                    }
                },
                "NSE_EQ|RELIANCE": {
                    "ff": {
                        "marketFF": {
                            "ltpc": {"ltp": 2450.5, ...},
                            "marketOHLC": {"ohlc": [{...}]},
                            "vtt": "123456",
                            "oi": "0"
                        }
                    }
                }
            }
        }
        """
        try:
            msg_type = data_dict.get("type", "")
            logger.debug(f"WS message received: type={msg_type}")
            feeds = data_dict.get("feeds", {})

            if not feeds:
                # market_info or other non-feed messages
                if msg_type == "market_info":
                    logger.debug(f"Market info received: {data_dict.get('marketInfo', {})}")
                return

            for instrument_key, feed_data in feeds.items():
                try:
                    tick = self._extract_tick(instrument_key, feed_data)
                    if tick and tick.get('ltp', 0) > 0:
                        logger.debug(f"Tick: {instrument_key} LTP={tick['ltp']} vol={tick.get('volume',0)} oi={tick.get('oi',0)}")
                        route_tick(tick)
                    else:
                        logger.debug(f"No LTP for {instrument_key}: {list(feed_data.keys())}")
                except Exception as e:
                    logger.error(f"Error processing feed for {instrument_key}: {e}")

        except Exception as e:
            logger.error(f"Error processing message: {e}")

    def _extract_tick(self, instrument_key, feed_data):
        """
        Extract normalized tick data from SDK decoded feed.

        Args:
            instrument_key: e.g. "NSE_INDEX|Nifty 50"
            feed_data: decoded protobuf dict for this instrument

        Returns:
            dict: normalized tick with instrument_key, ltp, volume, oi, etc.
        """
        tick = {
            'instrument_key': instrument_key,
            'ltp': 0,
            'volume': 0,
            'oi': 0,
            'bid': 0,
            'ask': 0,
        }

        # Handle LTPC mode (simple)
        ltpc = feed_data.get("ltpc")
        if ltpc:
            tick['ltp'] = float(ltpc.get("ltp", 0))
            tick['close'] = float(ltpc.get("cp", 0))

        # Handle full feed mode
        ff = feed_data.get("ff")
        if ff:
            # Market full feed (stocks, futures, options)
            market_ff = ff.get("marketFF")
            if market_ff:
                ltpc_data = market_ff.get("ltpc", {})
                tick['ltp'] = float(ltpc_data.get("ltp", 0))
                tick['close'] = float(ltpc_data.get("cp", 0))

                # Volume
                tick['volume'] = int(market_ff.get("vtt", 0))

                # OI (for derivatives)
                tick['oi'] = float(market_ff.get("oi", 0))

                # OHLC
                ohlc_data = market_ff.get("marketOHLC", {}).get("ohlc", [])
                if ohlc_data:
                    latest_ohlc = ohlc_data[-1]
                    tick['open'] = float(latest_ohlc.get("open", 0))
                    tick['high'] = float(latest_ohlc.get("high", 0))
                    tick['low'] = float(latest_ohlc.get("low", 0))
                    tick['close'] = float(latest_ohlc.get("close", 0))

                # Bid/Ask from market depth
                market_level = market_ff.get("marketLevel", {})
                bid_ask = market_level.get("bidAskQuote", [])
                if bid_ask:
                    tick['bid'] = float(bid_ask[0].get("bidP", 0))
                    tick['ask'] = float(bid_ask[0].get("askP", 0))

            # Index full feed (NIFTY spot)
            index_ff = ff.get("indexFF")
            if index_ff:
                ltpc_data = index_ff.get("ltpc", {})
                tick['ltp'] = float(ltpc_data.get("ltp", 0))
                tick['close'] = float(ltpc_data.get("cp", 0))

                ohlc_data = index_ff.get("marketOHLC", {}).get("ohlc", [])
                if ohlc_data:
                    latest_ohlc = ohlc_data[-1]
                    tick['open'] = float(latest_ohlc.get("open", 0))
                    tick['high'] = float(latest_ohlc.get("high", 0))
                    tick['low'] = float(latest_ohlc.get("low", 0))
                    tick['close'] = float(latest_ohlc.get("close", 0))

        return tick

    def _on_error(self, error):
        """Callback when error occurs"""
        logger.error(f"WebSocket error: {error}")
        self.is_connected = False
        update_state('system', {'status': 'ERROR'})

    def _on_close(self, *args):
        """Callback when connection closes"""
        logger.warning(f"WebSocket closed")
        self.is_connected = False
        update_state('system', {'status': 'DISCONNECTED'})

    def disconnect(self):
        """Close WebSocket connection"""
        if self.streamer:
            try:
                self.streamer.disconnect()
            except Exception:
                pass
            logger.info("WebSocket disconnected")


# Module-level instance
_ws_client = None


def start_websocket(symbols):
    """
    Start WebSocket connection

    Args:
        symbols: List of instrument keys to subscribe
    """
    global _ws_client
    _ws_client = UpstoxWebSocket(symbols)
    _ws_client.connect()


def stop_websocket():
    """Stop WebSocket connection"""
    global _ws_client
    if _ws_client:
        _ws_client.disconnect()


def subscribe_symbols(new_symbols):
    """
    Add new symbol subscriptions at runtime.
    
    Args:
        new_symbols: List of instrument keys to add
    """
    global _ws_client
    if _ws_client and _ws_client.streamer and _ws_client.is_connected:
        try:
            from config import upstox_config
            mode = upstox_config.SUBSCRIPTION_MODE
            _ws_client.streamer.subscribe(new_symbols, mode)
            logger.info(f"Subscribed to {len(new_symbols)} additional symbols")
        except Exception as e:
            logger.error(f"Failed to subscribe new symbols: {e}")
    else:
        logger.warning("Cannot subscribe: WebSocket not connected")
