"""Final entry decision gate"""
import logging
logger = logging.getLogger(__name__)


from core.state_manager import update_state

def confirmation_gate(intent, structure_ok, volume_ok):
    """
    Final safety check before trade.
    
    Args:
        intent (dict): Operator bias state {'direction':, 'confidence':}
        structure_ok (bool): Result from detect_structure
        volume_ok (bool): Result from volume confirmation (placeholder)
        
    Returns:
        bool: True if entry is approved
    """
    bias = intent.get('direction', 'NEUTRAL')
    confidence = intent.get('confidence', 0)
    
    # Logic:
    # 1. Bias must be BULLISH or BEARISH
    # 2. Confidence >= 70%
    # 3. Structure must be valid
    # 4. Volume must match (optional for now)
    
    is_confirmed = False
    reasons = []
    
    if bias == 'NEUTRAL':
        reasons.append("Bias is NEUTRAL")
    
    if confidence < 70:
        reasons.append(f"Low confidence ({confidence}%)")
        
    if not structure_ok:
        reasons.append("Structure not confirmed")
        
    # If all checks pass
    if (bias in ['BULLISH', 'BEARISH']) and (confidence >= 70) and structure_ok:
        is_confirmed = True
        reasons.append(f"CONFIRMED {bias}")
        
    # Update Global State
    update_state('confirmation', {
        'structure': structure_ok,
        'volume': volume_ok,
        'ready': is_confirmed
    })
    
    return is_confirmed
