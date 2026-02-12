"""Price structure confirmation"""
import logging
logger = logging.getLogger(__name__)

def detect_structure(candles, direction):
    """
    Check if price structure confirms the bias.
    
    Args:
        candles (list): List of candle dicts [{'open':, 'high':, 'low':, 'close':}, ...]
        direction (str): 'BULLISH' or 'BEARISH'

    Returns:
        bool: True if structure confirms direction
    """
    if len(candles) < 3:
        return False

    # Get last 3 completed candles (ignoring current forming candle if passed)
    # Assuming candles are ordered by time ascending
    
    c1 = candles[-3]
    c2 = candles[-2]
    c3 = candles[-1]
    
    if direction == 'BULLISH':
        # Check for Higher Highs and Higher Lows
        # Criteria: Most recent candle creates a new high or closes strong
        
        # Simple Logic: HH + HL sequence
        is_uptrend = (c3['low'] > c2['low']) and (c3['high'] > c2['high'])
        
        # confirm breakout of recent resistance (c1 high)
        breakout = c3['close'] > c1['high']
        
        return is_uptrend or breakout

    elif direction == 'BEARISH':
        # Check for Lower Lows and Lower Highs
        
        # Simple Logic: LL + LH sequence
        is_downtrend = (c3['high'] < c2['high']) and (c3['low'] < c2['low'])
        
        # confirm breakdown of recent support (c1 low)
        breakdown = c3['close'] < c1['low']
        
        return is_downtrend or breakdown

    return False
