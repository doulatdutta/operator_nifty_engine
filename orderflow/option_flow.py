"""Options order flow analysis — tracks call/put volume, OI, and PCR"""
import logging
from core.state_manager import update_state

logger = logging.getLogger(__name__)

# Internal state
OPTION_FLOW = {
    'calls': {},    # {instrument_key: {ltp, volume, oi, ...}}
    'puts': {},
    'total_call_volume': 0,
    'total_put_volume': 0,
    'total_call_oi': 0,
    'total_put_oi': 0,
    'pcr_volume': 1.0,
    'pcr_oi': 1.0,
}


def update_option_flow(tick):
    """
    Update option order flow metrics.
    
    Args:
        tick (dict): Tick data with instrument_key, ltp, volume, oi
    """
    instrument = tick.get('instrument_key', '')
    ltp = tick.get('ltp', 0)
    volume = tick.get('volume', 0)
    oi = tick.get('oi', 0)

    if not instrument:
        return

    option_data = {
        'ltp': ltp,
        'volume': volume,
        'oi': oi,
    }

    if 'CE' in instrument:
        OPTION_FLOW['calls'][instrument] = option_data
    elif 'PE' in instrument:
        OPTION_FLOW['puts'][instrument] = option_data
    else:
        return

    # Recalculate totals
    _recalculate_totals()


def _recalculate_totals():
    """Recalculate aggregate option metrics"""
    total_call_vol = sum(d.get('volume', 0) for d in OPTION_FLOW['calls'].values())
    total_put_vol = sum(d.get('volume', 0) for d in OPTION_FLOW['puts'].values())
    total_call_oi = sum(d.get('oi', 0) for d in OPTION_FLOW['calls'].values())
    total_put_oi = sum(d.get('oi', 0) for d in OPTION_FLOW['puts'].values())

    OPTION_FLOW['total_call_volume'] = total_call_vol
    OPTION_FLOW['total_put_volume'] = total_put_vol
    OPTION_FLOW['total_call_oi'] = total_call_oi
    OPTION_FLOW['total_put_oi'] = total_put_oi

    # PCR (Put Call Ratio) — > 1 = bearish sentiment, < 1 = bullish
    OPTION_FLOW['pcr_volume'] = round(total_put_vol / total_call_vol, 2) if total_call_vol > 0 else 1.0
    OPTION_FLOW['pcr_oi'] = round(total_put_oi / total_call_oi, 2) if total_call_oi > 0 else 1.0


def get_option_pressure():
    """
    Calculate option-based operator pressure score.
    
    Returns:
        dict: {
            'score': float (-100 to +100),  # positive = bullish
            'pcr_volume': float,
            'pcr_oi': float,
            'call_oi': int,
            'put_oi': int,
            'call_volume': int,
            'put_volume': int,
        }
    """
    pcr = OPTION_FLOW['pcr_oi']
    
    # PCR interpretation:
    # PCR > 1.2 = Puts dominate = contrarian BULLISH (operators selling puts)
    # PCR < 0.8 = Calls dominate = contrarian BEARISH (operators selling calls)
    # 0.8-1.2 = neutral
    
    if pcr > 1.5:
        score = 80  # Very bullish (extreme put writing)
    elif pcr > 1.2:
        score = 50
    elif pcr < 0.5:
        score = -80  # Very bearish (extreme call writing)
    elif pcr < 0.8:
        score = -50
    else:
        score = 0

    return {
        'score': score,
        'pcr_volume': OPTION_FLOW['pcr_volume'],
        'pcr_oi': OPTION_FLOW['pcr_oi'],
        'call_oi': OPTION_FLOW['total_call_oi'],
        'put_oi': OPTION_FLOW['total_put_oi'],
        'call_volume': OPTION_FLOW['total_call_volume'],
        'put_volume': OPTION_FLOW['total_put_volume'],
    }
