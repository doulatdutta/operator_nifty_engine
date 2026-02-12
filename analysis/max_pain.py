"""
Max Pain Calculator — Find the strike price where most options expire worthless
Operators often push price toward max pain on expiry day
"""

import logging

logger = logging.getLogger(__name__)


def calculate_max_pain(chain_data, current_price):
    """
    Calculate max pain strike
    
    Args:
        chain_data: list of strike dicts from option_flow.get_options_chain()
        current_price: current NIFTY spot price
        
    Returns:
        dict: {max_pain_strike, current_price, distance, pull_direction, strength}
    """
    if not chain_data or len(chain_data) == 0:
        return {
            'max_pain_strike': 0,
            'current_price': current_price,
            'distance': 0,
            'pull_direction': 'NEUTRAL',
            'strength': 0
        }
    
    # Build strike list and OI map
    strikes = []
    ce_oi_map = {}
    pe_oi_map = {}
    
    for strike_info in chain_data:
        strike = strike_info['strike']
        strikes.append(strike)
        ce_oi_map[strike] = strike_info.get('ce_oi', 0)
        pe_oi_map[strike] = strike_info.get('pe_oi', 0)
    
    # Calculate total pain for each strike
    pain_map = {}
    
    for test_strike in strikes:
        call_pain = 0
        put_pain = 0
        
        for strike in strikes:
            # Call pain: sum of (strike - test_strike) * CE OI for all strikes < test_strike
            if strike < test_strike:
                call_pain += (test_strike - strike) * ce_oi_map.get(strike, 0)
            
            # Put pain: sum of (test_strike - strike) * PE OI for all strikes > test_strike
            if strike > test_strike:
                put_pain += (strike - test_strike) * pe_oi_map.get(strike, 0)
        
        pain_map[test_strike] = call_pain + put_pain
    
    # Find strike with minimum pain
    if not pain_map:
        max_pain_strike = 0
    else:
        max_pain_strike = min(pain_map, key=pain_map.get)
    
    # Calculate distance and direction
    distance = current_price - max_pain_strike
    
    if distance > 0:
        pull_direction = 'DOWN'  # Price above max pain, likely to be pulled down
    elif distance < 0:
        pull_direction = 'UP'    # Price below max pain, likely to be pulled up
    else:
        pull_direction = 'NEUTRAL'
    
    # Strength: percentage distance from current price
    strength = abs(distance / current_price * 100) if current_price > 0 else 0
    
    return {
        'max_pain_strike': max_pain_strike,
        'current_price': current_price,
        'distance': round(distance, 2),
        'pull_direction': pull_direction,
        'strength': round(strength, 2)
    }


def get_max_pain():
    """
    Get current max pain calculation
    
    Returns:
        dict: max pain data
    """
    from orderflow.option_flow import get_options_chain
    from core.state_manager import get_state
    
    chain = get_options_chain()
    nifty_state = get_state('nifty')
    current_price = nifty_state.get('ltp', 0)
    
    return calculate_max_pain(chain, current_price)
