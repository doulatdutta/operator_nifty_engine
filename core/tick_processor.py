"""
Normalizes and validates incoming tick data
"""

import logging
from datetime import datetime

logger = logging.getLogger(__name__)


def process_tick(raw_tick):
    """
    Normalize raw tick data from Upstox

    Args:
        raw_tick: Raw tick data from WebSocket

    Returns:
        dict: Normalized tick data
    """
    try:
        # Extract fields based on Upstox tick structure
        normalized = {
            'instrument_key': raw_tick.get('instrument_key', ''),
            'ltp': raw_tick.get('ltp', 0.0),
            'volume': raw_tick.get('volume', 0),
            'oi': raw_tick.get('oi', 0),
            'bid': raw_tick.get('bid', 0.0),
            'ask': raw_tick.get('ask', 0.0),
            'timestamp': _parse_timestamp(raw_tick.get('timestamp'))
        }

        # Validation
        if not _validate_tick(normalized):
            return None

        return normalized

    except Exception as e:
        logger.error(f"Tick processing error: {e}")
        return None


def _parse_timestamp(ts):
    """Parse timestamp from tick"""
    if isinstance(ts, str):
        try:
            return datetime.fromisoformat(ts)
        except:
            return datetime.now()
    return datetime.now()


def _validate_tick(tick):
    """Validate tick data"""
    if not tick['instrument_key']:
        return False
    if tick['ltp'] <= 0:
        return False
    return True
