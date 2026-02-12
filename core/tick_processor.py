"""
Normalizes and validates incoming tick data
"""

import logging
from datetime import datetime

logger = logging.getLogger(__name__)


def process_tick(raw_tick):
    """
    Normalize raw tick data from Upstox SDK

    Args:
        raw_tick: Tick data dict (already decoded by SDK or _extract_tick)
            Expected keys: instrument_key, ltp, volume, oi, bid, ask, etc.

    Returns:
        dict: Normalized tick data
    """
    try:
        # Extract fields — tick is already a flat dict from _extract_tick
        normalized = {
            'instrument_key': raw_tick.get('instrument_key', ''),
            'ltp': float(raw_tick.get('ltp', 0.0)),
            'volume': int(raw_tick.get('volume', 0)),
            'oi': float(raw_tick.get('oi', 0)),
            'bid': float(raw_tick.get('bid', 0.0)),
            'ask': float(raw_tick.get('ask', 0.0)),
            'open': float(raw_tick.get('open', 0.0)),
            'high': float(raw_tick.get('high', 0.0)),
            'low': float(raw_tick.get('low', 0.0)),
            'close': float(raw_tick.get('close', 0.0)),
            'timestamp': datetime.now()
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
        logger.warning(f"Discarding tick missing instrument_key: {tick}")
        return False
    if tick['ltp'] <= 0:
        logger.debug(f"Discarding tick with invalid LTP for {tick['instrument_key']}: ltp={tick['ltp']}")
        return False
    return True
