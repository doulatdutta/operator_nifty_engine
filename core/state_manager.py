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
        'trend': 'NEUTRAL',
        'last_update': None
    },
    'heavy_stocks': {},
    'options': {
        'calls': {},
        'puts': {},
        'pcr': 1.0
    },
    'futures': {
        'ltp': 0,
        'oi': 0,
        'oi_change': 0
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
                GLOBAL_STATE['nifty']['ltp'] = data.get('ltp', 0)
                GLOBAL_STATE['nifty']['last_update'] = datetime.now()

            elif category == 'stocks':
                instrument = data['instrument_key']
                GLOBAL_STATE['heavy_stocks'][instrument] = {
                    'ltp': data.get('ltp', 0),
                    'volume': data.get('volume', 0),
                    'flow_score': 0  # Will be calculated by stock_flow module
                }

            elif category == 'options':
                instrument = data['instrument_key']
                if 'CE' in instrument:
                    GLOBAL_STATE['options']['calls'][instrument] = data
                elif 'PE' in instrument:
                    GLOBAL_STATE['options']['puts'][instrument] = data

            elif category == 'operator_bias':
                GLOBAL_STATE['operator_bias'] = data

            elif category == 'trade_signal':
                GLOBAL_STATE['trade_signal'] = data

            elif category == 'confirmation':
                GLOBAL_STATE['confirmation'].update(data)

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
