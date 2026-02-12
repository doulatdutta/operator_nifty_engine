"""Final verdict generator"""
import logging
from core.state_manager import get_state, update_state
logger = logging.getLogger(__name__)


def generate_verdict():
    """
    Generate final trading verdict based on global state.
    Uses Operator Bias and Confirmation signals.
    """
    state = get_state()
    
    bias_data = state.get('operator_bias', {})
    conf_data = state.get('confirmation', {})
    nifty_ltp = state.get('nifty', {}).get('ltp', 0)
    
    bias = bias_data.get('direction', 'NEUTRAL')
    confidence = bias_data.get('confidence', 0)
    
    is_confirmed = conf_data.get('ready', False) # Output of confirmation_gate
    
    action = 'NO TRADE'
    strike = None
    reason = "Waiting for setup"
    exit_logic = ""
    
    # Verdict Logic
    if bias == 'BULLISH' and confidence >= 70 and is_confirmed:
        action = 'BUY CE'
        reason = f"Operator Long ({confidence}%) + Structure Confirmed"
        
        # Strike Selection: Nearest ATM (round to nearest 50)
        if nifty_ltp > 0:
            strike_price = round(nifty_ltp / 50) * 50
            strike = f"{strike_price} CE"
            
        exit_logic = "Exit on structure break (LH/LL) or Volume drop"

    elif bias == 'BEARISH' and confidence >= 70 and is_confirmed:
        action = 'BUY PE'
        reason = f"Operator Short ({confidence}%) + Structure Confirmed"
        
        # Strike Selection
        if nifty_ltp > 0:
            strike_price = round(nifty_ltp / 50) * 50
            strike = f"{strike_price} PE"
            
        exit_logic = "Exit on structure break (HH/HL) or Volume drop"
        
    else:
        # Detailed reasons for NO TRADE
        if bias == 'NEUTRAL':
            reason = "Market is choppy/neutral"
        elif confidence < 70:
            reason = f"Low confidence ({confidence}%)"
        elif not is_confirmed:
            reason = "Waiting for structure confirmation"

    verdict = {
        'action': action,
        'strike': strike,
        'reason': reason,
        'exit_logic': exit_logic,
        'timestamp': state.get('system', {}).get('last_heartbeat') # Use system time
    }

    update_state('trade_signal', verdict)
    return verdict
