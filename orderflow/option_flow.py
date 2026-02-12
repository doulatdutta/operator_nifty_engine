"""Options order flow analysis — tracks call/put volume, OI, bid/ask per strike"""
import logging
from core.state_manager import update_state, get_state

logger = logging.getLogger(__name__)

# Internal state
OPTION_FLOW = {
    'calls': {},    # {instrument_key: {ltp, volume, oi, bid, ask, strike, ...}}
    'puts': {},
    'total_call_volume': 0,
    'total_put_volume': 0,
    'total_call_oi': 0,
    'total_put_oi': 0,
    'pcr_volume': 1.0,
    'pcr_oi': 1.0,
}

# Mapping: instrument_key -> {strike, type}
_key_to_strike = {}


def register_option_keys(strike_map):
    """
    Register the mapping from instrument keys to strike prices.
    Called once after instrument master lookup.
    
    Args:
        strike_map: {strike: {ce_key, pe_key, ce_symbol, pe_symbol}}
    """
    global _key_to_strike
    for strike, info in strike_map.items():
        if 'ce_key' in info:
            _key_to_strike[info['ce_key']] = {'strike': float(strike), 'type': 'CE'}
        if 'pe_key' in info:
            _key_to_strike[info['pe_key']] = {'strike': float(strike), 'type': 'PE'}
    logger.info(f"Registered {len(_key_to_strike)} option key mappings")


def update_option_flow(tick):
    """
    Update option order flow metrics.
    
    Args:
        tick (dict): Tick data with instrument_key, ltp, volume, oi, bid, ask
    """
    instrument = tick.get('instrument_key', '')
    ltp = tick.get('ltp', 0)
    volume = tick.get('volume', 0)
    oi = tick.get('oi', 0)
    bid = tick.get('bid', 0)
    ask = tick.get('ask', 0)

    if not instrument:
        return

    # Look up strike info
    strike_info = _key_to_strike.get(instrument)
    
    # If not registered, try to infer from key name
    if not strike_info:
        if 'CE' in instrument:
            strike_info = {'strike': 0, 'type': 'CE'}
        elif 'PE' in instrument:
            strike_info = {'strike': 0, 'type': 'PE'}
        else:
            return

    option_data = {
        'ltp': ltp,
        'volume': volume,
        'oi': oi,
        'bid': bid,
        'ask': ask,
        'strike': strike_info['strike'],
    }

    if strike_info['type'] == 'CE':
        OPTION_FLOW['calls'][instrument] = option_data
    elif strike_info['type'] == 'PE':
        OPTION_FLOW['puts'][instrument] = option_data

    # Recalculate totals
    _recalculate_totals()

    # Update per-option state
    update_state('options', {
        'instrument_key': instrument,
        'ltp': ltp,
        'volume': volume,
        'oi': oi,
    })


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

    OPTION_FLOW['pcr_volume'] = round(total_put_vol / total_call_vol, 2) if total_call_vol > 0 else 1.0
    OPTION_FLOW['pcr_oi'] = round(total_put_oi / total_call_oi, 2) if total_call_oi > 0 else 1.0


def get_options_chain():
    """
    Get organized options chain data for dashboard display.
    
    Returns:
        list of dicts, one per strike, sorted by strike
    """
    # Group by strike
    chain = {}
    
    for key, data in OPTION_FLOW['calls'].items():
        strike = data['strike']
        if strike not in chain:
            chain[strike] = {'strike': strike, 'ce': {}, 'pe': {}}
        chain[strike]['ce'] = {
            'ltp': data['ltp'],
            'volume': data['volume'],
            'oi': data['oi'],
            'bid': data.get('bid', 0),
            'ask': data.get('ask', 0),
        }
    
    for key, data in OPTION_FLOW['puts'].items():
        strike = data['strike']
        if strike not in chain:
            chain[strike] = {'strike': strike, 'ce': {}, 'pe': {}}
        chain[strike]['pe'] = {
            'ltp': data['ltp'],
            'volume': data['volume'],
            'oi': data['oi'],
            'bid': data.get('bid', 0),
            'ask': data.get('ask', 0),
        }
    
    return sorted(chain.values(), key=lambda x: x['strike'])


def get_option_pressure():
    """
    Calculate option-based operator pressure score.
    """
    pcr = OPTION_FLOW['pcr_oi']
    
    if pcr > 1.5:
        score = 80
    elif pcr > 1.2:
        score = 50
    elif pcr < 0.5:
        score = -80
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
