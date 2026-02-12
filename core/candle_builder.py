"""
Builds OHLCV candles from tick data
"""

import logging
from datetime import datetime, timedelta
from collections import defaultdict

logger = logging.getLogger(__name__)

# In-memory candle storage
_candles = defaultdict(lambda: defaultdict(list))


def update_candle(tick, timeframe='1min'):
    """
    Update candle with new tick

    Args:
        tick: Normalized tick data
        timeframe: Candle timeframe (1min, 5min, 15min)
    """
    try:
        instrument_key = tick['instrument_key']
        timestamp = tick['timestamp']
        ltp = tick['ltp']
        volume = tick['volume']

        # Get candle time bucket
        candle_time = _get_candle_bucket(timestamp, timeframe)

        # Get or create candle
        candle = _get_or_create_candle(instrument_key, candle_time, timeframe)

        # Update OHLCV
        candle['high'] = max(candle['high'], ltp)
        candle['low'] = min(candle['low'], ltp)
        candle['close'] = ltp
        candle['volume'] = volume
        candle['timestamp'] = timestamp

    except Exception as e:
        logger.error(f"Candle update error: {e}")


def _get_candle_bucket(timestamp, timeframe):
    """Get time bucket for candle"""
    if timeframe == '1min':
        return timestamp.replace(second=0, microsecond=0)
    elif timeframe == '5min':
        minute = (timestamp.minute // 5) * 5
        return timestamp.replace(minute=minute, second=0, microsecond=0)
    elif timeframe == '15min':
        minute = (timestamp.minute // 15) * 15
        return timestamp.replace(minute=minute, second=0, microsecond=0)
    return timestamp


def _get_or_create_candle(instrument_key, candle_time, timeframe):
    """Get existing candle or create new one"""
    candles_list = _candles[instrument_key][timeframe]

    # Check if candle exists for this time
    for candle in candles_list:
        if candle['time'] == candle_time:
            return candle

    # Create new candle
    new_candle = {
        'time': candle_time,
        'open': 0,
        'high': 0,
        'low': float('inf'),
        'close': 0,
        'volume': 0,
        'timestamp': None
    }

    candles_list.append(new_candle)
    return new_candle


def get_candles(instrument_key, timeframe='1min', count=50):
    """
    Get recent candles for instrument

    Args:
        instrument_key: Instrument identifier
        timeframe: Candle timeframe
        count: Number of candles to return

    Returns:
        list: Recent candles
    """
    candles_list = _candles[instrument_key][timeframe]
    return candles_list[-count:] if candles_list else []
