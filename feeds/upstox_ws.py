"""
Upstox WebSocket client for real-time market data
"""

import json
import logging
import websocket
import threading
import time
from config import upstox_config
from feeds.feed_router import route_tick

logger = logging.getLogger(__name__)


class UpstoxWebSocket:
    """WebSocket client for Upstox market data feed"""

    def __init__(self, symbols):
        """
        Initialize WebSocket client

        Args:
            symbols: List of instrument keys to subscribe
        """
        self.symbols = symbols
        self.ws = None
        self.is_connected = False
        self.reconnect_delay = upstox_config.WS_RECONNECT_DELAY

    def connect(self):
        """Establish WebSocket connection"""
        try:
            # WebSocket URL with access token
            ws_url = f"{upstox_config.WEBSOCKET_URL}?access_token={upstox_config.ACCESS_TOKEN}"

            self.ws = websocket.WebSocketApp(
                ws_url,
                on_open=self._on_open,
                on_message=self._on_message,
                on_error=self._on_error,
                on_close=self._on_close
            )

            # Run WebSocket in separate thread
            ws_thread = threading.Thread(target=self.ws.run_forever)
            ws_thread.daemon = True
            ws_thread.start()

            logger.info("WebSocket connection initiated")

        except Exception as e:
            logger.error(f"WebSocket connection error: {e}")
            self._reconnect()

    def _on_open(self, ws):
        """Callback when WebSocket connection opens"""
        logger.info("WebSocket connected")
        self.is_connected = True

        # Subscribe to symbols
        self._subscribe()

    def _on_message(self, ws, message):
        """
        Callback when message received

        Args:
            message: Raw message from WebSocket
        """
        try:
            # Parse message (binary or JSON depending on Upstox format)
            tick_data = self._parse_message(message)

            if tick_data:
                # Route tick to appropriate handlers
                route_tick(tick_data)

        except Exception as e:
            logger.error(f"Error processing message: {e}")

    def _on_error(self, ws, error):
        """Callback when error occurs"""
        logger.error(f"WebSocket error: {error}")
        self.is_connected = False

    def _on_close(self, ws, close_status_code, close_msg):
        """Callback when connection closes"""
        logger.warning(f"WebSocket closed: {close_status_code} - {close_msg}")
        self.is_connected = False

        # Attempt reconnection
        self._reconnect()

    def _subscribe(self):
        """Subscribe to market data for configured symbols"""
        try:
            # Upstox subscription message format
            subscription_message = {
                "guid": "someguid",
                "method": "sub",
                "data": {
                    "mode": upstox_config.SUBSCRIPTION_MODE,
                    "instrumentKeys": self.symbols
                }
            }

            self.ws.send(json.dumps(subscription_message))
            logger.info(f"Subscribed to {len(self.symbols)} symbols")

        except Exception as e:
            logger.error(f"Subscription error: {e}")

    def _parse_message(self, message):
        """
        Parse incoming message from Upstox

        Args:
            message: Raw message (binary or JSON)

        Returns:
            dict: Parsed tick data
        """
        try:
            # Upstox sends binary protobuf messages
            # You may need to use upstox-python-sdk's decoder
            # For now, assuming JSON format for simplicity

            if isinstance(message, str):
                data = json.loads(message)
            else:
                # Binary protobuf - needs proper decoder
                # Use upstox.MarketDataFeed.FeedResponse
                data = self._decode_binary(message)

            return data

        except Exception as e:
            logger.error(f"Message parsing error: {e}")
            return None

    def _decode_binary(self, binary_data):
        """
        Decode binary protobuf message

        Note: Implement proper protobuf decoding using upstox-python-sdk
        """
        # TODO: Implement actual protobuf decoding
        # from upstox_client import MarketDataFeed
        # decoded = MarketDataFeed.FeedResponse()
        # decoded.ParseFromString(binary_data)

        return None

    def _reconnect(self):
        """Attempt to reconnect after delay"""
        logger.info(f"Reconnecting in {self.reconnect_delay} seconds...")
        time.sleep(self.reconnect_delay)
        self.connect()

    def disconnect(self):
        """Close WebSocket connection"""
        if self.ws:
            self.ws.close()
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
