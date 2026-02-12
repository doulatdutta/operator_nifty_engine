"""
Global state management for the system
This is the single source of truth that feeds the dashboard
"""

import logging
from datetime import datetime
from threading import Lock

logger = logging.getLogger(__name__)

# Thread-safe global state
_state_lock = Lock()

GLOBAL_STATE = {
    'nifty': {
        'ltp': 0,
        'change': 0,
        'pct_change': 0,
        'open': 0,
        'high': 0,
        'low': 0,
        'trend': 'NEUTRAL',
        'last_update': None
    },
    'heavy_stocks': {},
    'options': {
        'calls': {},
        'puts': {},
        'pcr': 1.0,
        'total_call_volume': 0,
        'total_put_volume': 0,
        'total_call_oi': 0,
        'total_put_oi': 0,
    },
    'futures': {
        'ltp': 0,
        'oi': 0,
        'oi_change': 0,
        'volume': 0,
        'premium': 0,
    },
    'operator_bias': {
        'direction': 'NEUTRAL',
        'confidence': 0,
        'reasoning': []
    },
    'trade_signal': {
        'action': 'NO TRADE',
        'strike': None,
        'entry_price': 0,
        'sl': 0,
        'target': 0,
        'reason': '',
        'exit_logic': '',
        'timestamp': None
    },
    'confirmation': {
        'structure': False,
        'volume': False,
        'ready': False
    },
    'system': {
        'status': 'INITIALIZING',
        'errors': [],
        'last_heartbeat': datetime.now()
    }
}


def update_state(category, data):
    """
    Thread-safe state update

    Args:
        category: State category (nifty, stocks, options, etc.)
        data: Data to update
    """
    with _state_lock:
        try:
            if category == 'nifty':
                ltp = data.get('ltp', 0)
                GLOBAL_STATE['nifty']['ltp'] = ltp
                GLOBAL_STATE['nifty']['last_update'] = datetime.now()
                
                # Track open/high/low
                if GLOBAL_STATE['nifty']['open'] == 0:
                    GLOBAL_STATE['nifty']['open'] = ltp
                if ltp > GLOBAL_STATE['nifty']['high']:
                    GLOBAL_STATE['nifty']['high'] = ltp
                if GLOBAL_STATE['nifty']['low'] == 0 or ltp < GLOBAL_STATE['nifty']['low']:
                    GLOBAL_STATE['nifty']['low'] = ltp
                
                # Calculate change from open
                if GLOBAL_STATE['nifty']['open'] > 0:
                    change = ltp - GLOBAL_STATE['nifty']['open']
                    GLOBAL_STATE['nifty']['change'] = round(change, 2)
                    GLOBAL_STATE['nifty']['pct_change'] = round(
                        change / GLOBAL_STATE['nifty']['open'] * 100, 2)

            elif category == 'stocks':
                instrument = data['instrument_key']
                GLOBAL_STATE['heavy_stocks'][instrument] = {
                    'name': data.get('name', instrument.split('|')[1] if '|' in instrument else instrument),
                    'ltp': data.get('ltp', 0),
                    'volume': data.get('volume', 0),
                    'change': data.get('change', 0),
                    'pct_change': data.get('pct_change', 0),
                    'flow_score': data.get('flow_score', 0),
                    'buy_volume': data.get('buy_volume', 0),
                    'sell_volume': data.get('sell_volume', 0),
                }

            elif category == 'options':
                instrument = data.get('instrument_key', '')
                if 'CE' in instrument:
                    GLOBAL_STATE['options']['calls'][instrument] = {
                        'ltp': data.get('ltp', 0),
                        'volume': data.get('volume', 0),
                        'oi': data.get('oi', 0),
                    }
                elif 'PE' in instrument:
                    GLOBAL_STATE['options']['puts'][instrument] = {
                        'ltp': data.get('ltp', 0),
                        'volume': data.get('volume', 0),
                        'oi': data.get('oi', 0),
                    }

            elif category == 'options_summary':
                # Bulk update from option_flow module
                GLOBAL_STATE['options']['total_call_volume'] = data.get('call_volume', 0)
                GLOBAL_STATE['options']['total_put_volume'] = data.get('put_volume', 0)
                GLOBAL_STATE['options']['total_call_oi'] = data.get('call_oi', 0)
                GLOBAL_STATE['options']['total_put_oi'] = data.get('put_oi', 0)
                GLOBAL_STATE['options']['pcr'] = data.get('pcr_oi', 1.0)

            elif category == 'options_meta':
                # Store option chain metadata (strike map, ATM, expiry)
                GLOBAL_STATE['options']['atm_strike'] = data.get('atm_strike', 0)
                GLOBAL_STATE['options']['strikes'] = data.get('strikes', [])
                GLOBAL_STATE['options']['expiry'] = data.get('expiry', '')
                GLOBAL_STATE['options']['strike_map'] = data.get('strike_map', {})

            elif category == 'futures':
                GLOBAL_STATE['futures'].update({
                    'ltp': data.get('ltp', 0),
                    'oi': data.get('oi', 0),
                    'oi_change': data.get('oi_change', 0),
                    'volume': data.get('volume', 0),
                    'premium': data.get('premium', 0),
                })

            elif category == 'operator_bias':
                GLOBAL_STATE['operator_bias'] = data

            elif category == 'trade_signal':
                GLOBAL_STATE['trade_signal'] = data

            elif category == 'confirmation':
                GLOBAL_STATE['confirmation'].update(data)

            elif category == 'system':
                GLOBAL_STATE['system'].update(data)

            # Update heartbeat
            GLOBAL_STATE['system']['last_heartbeat'] = datetime.now()

        except Exception as e:
            logger.error(f"State update error: {e}")


def get_state(category=None):
    """
    Thread-safe state retrieval

    Args:
        category: Specific category or None for full state

    Returns:
        dict: Requested state data
    """
    with _state_lock:
        if category:
            return GLOBAL_STATE.get(category, {})
        return GLOBAL_STATE.copy()


def reset_state():
    """Reset state to initial values"""
    with _state_lock:
        GLOBAL_STATE['operator_bias']['direction'] = 'NEUTRAL'
        GLOBAL_STATE['operator_bias']['confidence'] = 0
        GLOBAL_STATE['trade_signal']['action'] = 'NO TRADE'
        GLOBAL_STATE['confirmation']['ready'] = False
