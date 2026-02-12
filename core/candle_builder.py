"""
Builds OHLC candles from tick data (works without volume in ltpc mode)
"""

import logging
import math
from datetime import datetime
from collections import defaultdict

logger = logging.getLogger(__name__)

# In-memory candle storage
_candles = defaultdict(lambda: defaultdict(list))


def update_candle(tick, timeframe='1min'):
    """
    Update candle with new tick

    Args:
        tick: Normalized tick data (must have instrument_key, ltp, timestamp)
        timeframe: Candle timeframe (1min, 5min, 15min)
    """
    try:
        instrument_key = tick['instrument_key']
        timestamp = tick.get('timestamp', datetime.now())
        ltp = tick['ltp']

        if ltp <= 0:
            return

        # Get candle time bucket
        candle_time = _get_candle_bucket(timestamp, timeframe)

        # Get or create candle
        candle = _get_or_create_candle(instrument_key, candle_time, timeframe, ltp)

        # Update OHLC
        candle['high'] = max(candle['high'], ltp)
        candle['low'] = min(candle['low'], ltp)
        candle['close'] = ltp
        candle['volume'] += tick.get('volume', 0)
        candle['tick_count'] += 1
        candle['timestamp'] = timestamp.isoformat() if isinstance(timestamp, datetime) else str(timestamp)

    except Exception as e:
        logger.error(f"Candle update error: {e}")


def _get_candle_bucket(timestamp, timeframe):
    """Get time bucket for candle"""
    if isinstance(timestamp, str):
        try:
            timestamp = datetime.fromisoformat(timestamp)
        except Exception:
            timestamp = datetime.now()

    if timeframe == '1min':
        return timestamp.replace(second=0, microsecond=0)
    elif timeframe == '5min':
        minute = (timestamp.minute // 5) * 5
        return timestamp.replace(minute=minute, second=0, microsecond=0)
    elif timeframe == '15min':
        minute = (timestamp.minute // 15) * 15
        return timestamp.replace(minute=minute, second=0, microsecond=0)
    return timestamp


def _get_or_create_candle(instrument_key, candle_time, timeframe, ltp):
    """Get existing candle or create new one with proper OHLC initialization"""
    candles_list = _candles[instrument_key][timeframe]

    # Check if candle exists for this time bucket
    if candles_list and candles_list[-1]['time'] == candle_time:
        return candles_list[-1]

    # Create new candle with LTP as initial OHLC
    new_candle = {
        'time': candle_time,
        'open': ltp,
        'high': ltp,
        'low': ltp,
        'close': ltp,
        'volume': 0,
        'tick_count': 0,
        'timestamp': candle_time.isoformat() if isinstance(candle_time, datetime) else str(candle_time),
    }

    candles_list.append(new_candle)

    # Keep max 500 candles per instrument/timeframe
    if len(candles_list) > 500:
        _candles[instrument_key][timeframe] = candles_list[-500:]

    return new_candle


def get_candles(instrument_key, timeframe='1min', count=50):
    """
    Get recent candles for instrument

    Args:
        instrument_key: Instrument identifier
        timeframe: Candle timeframe
        count: Number of candles to return

    Returns:
        list: Recent candles as serializable dicts
    """
    candles_list = _candles[instrument_key][timeframe]
    if not candles_list:
        return []

    recent = candles_list[-count:]

    # Convert to serializable format
    result = []
    for c in recent:
        t = c['time']
        result.append({
            'timestamp': t.isoformat() if isinstance(t, datetime) else str(t),
            'open': c['open'],
            'high': c['high'],
            'low': c['low'],
            'close': c['close'],
            'volume': c['volume'],
        })

    return result
