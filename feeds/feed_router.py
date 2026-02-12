"""
Routes incoming ticks to appropriate processing modules
"""

import logging
from core.tick_processor import process_tick
from core.state_manager import update_state

logger = logging.getLogger(__name__)

# Registry of known option/futures instrument keys
_option_keys = set()  # All subscribed option instrument keys
_futures_keys = set()  # All subscribed futures instrument keys


def register_option_key(instrument_key):
    """Register an instrument key as an option for routing"""
    _option_keys.add(instrument_key)


def register_futures_key(instrument_key):
    """Register an instrument key as futures for routing"""
    _futures_keys.add(instrument_key)


def route_tick(tick_data):
    """
    Route tick to appropriate handlers

    Args:
        tick_data: Parsed tick data from WebSocket
    """
    try:
        # Normalize tick data
        normalized_tick = process_tick(tick_data)

        if not normalized_tick:
            return

        instrument_key = normalized_tick['instrument_key']

        # Route based on instrument type
        if 'INDEX' in instrument_key:
            _route_index_tick(normalized_tick)
        elif instrument_key in _option_keys:
            _route_option_tick(normalized_tick)
        elif instrument_key in _futures_keys:
            _route_futures_tick(normalized_tick)
        elif 'EQ' in instrument_key:
            _route_stock_tick(normalized_tick)
        elif 'FO' in instrument_key:
            # Unknown FO instrument — check if it could be option or futures
            # Try option_flow first (most FO subscriptions are options)
            _route_option_tick(normalized_tick)
        else:
            logger.warning(f"Unknown instrument type: {instrument_key}")

    except Exception as e:
        logger.error(f"Tick routing error: {e}")


def _route_index_tick(tick):
    """Route NIFTY spot tick"""
    from orderflow.stock_flow import update_index_flow
    from orderflow.futures_flow import update_spot_price
    from core.candle_builder import update_candle

    update_index_flow(tick)
    update_candle(tick, timeframe='1min')
    update_state('nifty', tick)
    
    # Update spot price for futures premium calculation
    update_spot_price(tick.get('ltp', 0))


def _route_option_tick(tick):
    """Route NIFTY options tick"""
    from orderflow.option_flow import update_option_flow
    from analysis.market_pulse import record_option_tick

    update_option_flow(tick)
    record_option_tick(tick.get('instrument_key', ''), tick)


def _route_futures_tick(tick):
    """Route NIFTY futures tick"""
    from orderflow.futures_flow import update_futures_flow
    from analysis.market_pulse import record_futures_tick

    update_futures_flow(tick)
    record_futures_tick(tick)


def _route_stock_tick(tick):
    """Route heavyweight stock tick"""
    from orderflow.stock_flow import update_stock_flow
    from analysis.market_pulse import record_stock_tick

    update_stock_flow(tick)
    record_stock_tick(tick.get('instrument_key', ''), tick)
