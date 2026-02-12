"""Futures order flow analysis — tracks OI, OI change, premium/discount"""
import logging
from core.state_manager import update_state

logger = logging.getLogger(__name__)

# Internal state
FUTURES_FLOW = {
    'ltp': 0,
    'oi': 0,
    'prev_oi': 0,
    'oi_change': 0,
    'volume': 0,
    'spot_price': 0,
    'premium': 0,  # Futures - Spot
}


def update_futures_flow(tick):
    """
    Update futures order flow metrics.
    
    Args:
        tick (dict): Tick data with ltp, volume, oi
    """
    ltp = tick.get('ltp', 0)
    oi = tick.get('oi', 0)
    volume = tick.get('volume', 0)

    FUTURES_FLOW['ltp'] = ltp
    FUTURES_FLOW['volume'] = volume

    # Track OI change
    if oi > 0:
        if FUTURES_FLOW['prev_oi'] == 0:
            FUTURES_FLOW['prev_oi'] = oi  # First reading
        FUTURES_FLOW['oi_change'] = oi - FUTURES_FLOW['prev_oi']
        FUTURES_FLOW['oi'] = oi

    # Update state for dashboard
    update_state('futures', {
        'ltp': ltp,
        'oi': FUTURES_FLOW['oi'],
        'oi_change': FUTURES_FLOW['oi_change'],
        'volume': volume,
        'premium': FUTURES_FLOW['premium'],
    })


def update_spot_price(spot_ltp):
    """Update spot price for premium calculation"""
    FUTURES_FLOW['spot_price'] = spot_ltp
    if FUTURES_FLOW['ltp'] > 0 and spot_ltp > 0:
        FUTURES_FLOW['premium'] = round(FUTURES_FLOW['ltp'] - spot_ltp, 2)


def get_futures_signal():
    """
    Analyze futures data for operator signals.
    
    Returns:
        dict with score and analysis
    """
    oi_change = FUTURES_FLOW['oi_change']
    premium = FUTURES_FLOW['premium']
    
    # OI + Price analysis:
    # Price up + OI up = Long buildup (BULLISH)
    # Price down + OI up = Short buildup (BEARISH)
    # Price up + OI down = Short covering (mildly BULLISH)
    # Price down + OI down = Long unwinding (mildly BEARISH)
    
    signal = 'NEUTRAL'
    score = 0
    
    if oi_change > 0 and premium > 0:
        signal = 'LONG_BUILDUP'
        score = min(70, abs(oi_change) / 100)  # Scale based on OI change magnitude
    elif oi_change > 0 and premium < 0:
        signal = 'SHORT_BUILDUP'
        score = -min(70, abs(oi_change) / 100)
    elif oi_change < 0 and premium > 0:
        signal = 'SHORT_COVERING'
        score = 30
    elif oi_change < 0 and premium < 0:
        signal = 'LONG_UNWINDING'
        score = -30

    return {
        'signal': signal,
        'score': score,
        'oi': FUTURES_FLOW['oi'],
        'oi_change': oi_change,
        'premium': premium,
    }
