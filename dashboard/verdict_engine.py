"""Final verdict generator"""
import logging
from core.state_manager import get_state, update_state
logger = logging.getLogger(__name__)

def generate_verdict():
    """Generate final trading verdict"""
    state = get_state()

    verdict = {
        'action': 'NO TRADE',
        'strike': None,
        'reason': 'Waiting for signals',
        'exit_logic': ''
    }

    update_state('trade_signal', verdict)
    return verdict
