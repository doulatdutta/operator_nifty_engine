"""
Routes incoming ticks to appropriate processing modules
"""

import logging
from core.tick_processor import process_tick
from core.state_manager import update_state

logger = logging.getLogger(__name__)


def route_tick(tick_data):
    """
    Route tick to appropriate handlers

    Args:
        tick_data: Parsed tick data from WebSocket

    Tick data structure (example):
    {
        'instrument_key': 'NSE_EQ|RELIANCE',
        'ltp': 2450.50,
        'volume': 1234567,
        'oi': 0,  # Only for derivatives
        'bid': 2450.00,
        'ask': 2451.00,
        'timestamp': '2026-02-08 10:30:15'
    }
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
        elif 'FO' in instrument_key and ('CE' in instrument_key or 'PE' in instrument_key):
            _route_option_tick(normalized_tick)
        elif 'FO' in instrument_key:
            _route_futures_tick(normalized_tick)
        elif 'EQ' in instrument_key:
            _route_stock_tick(normalized_tick)
        else:
            logger.warning(f"Unknown instrument type: {instrument_key}")

    except Exception as e:
        logger.error(f"Tick routing error: {e}")


def _route_index_tick(tick):
    """Route NIFTY spot tick"""
    from orderflow.stock_flow import update_index_flow

    update_index_flow(tick)
    update_state('nifty', tick)


def _route_option_tick(tick):
    """Route NIFTY options tick"""
    from orderflow.option_flow import update_option_flow

    update_option_flow(tick)
    update_state('options', tick)


def _route_futures_tick(tick):
    """Route NIFTY futures tick"""
    from orderflow.futures_flow import update_futures_flow

    update_futures_flow(tick)
    update_state('futures', tick)


def _route_stock_tick(tick):
    """Route heavyweight stock tick"""
    from orderflow.stock_flow import update_stock_flow

    update_stock_flow(tick)
    update_state('stocks', tick)
