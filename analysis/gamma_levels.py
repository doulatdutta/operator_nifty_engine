"""
Gamma Levels — Calculate gamma for each strike to identify support/resistance zones
High gamma strikes = where market makers hedge most = price tends to stick
"""

import logging
import math

logger = logging.getLogger(__name__)

# Constants for Black-Scholes gamma calculation
RISK_FREE_RATE = 0.07  # 7% annual risk-free rate
DAYS_IN_YEAR = 365


def calculate_gamma(spot_price, strike, time_to_expiry_days, volatility=0.15, option_type='CE'):
    """
    Calculate gamma using Black-Scholes approximation
    
    Args:
        spot_price: current NIFTY price
        strike: option strike price
        time_to_expiry_days: days until expiry
        volatility: implied volatility (default 15%)
        option_type: 'CE' or 'PE'
        
    Returns:
        float: gamma value
    """
    if spot_price <= 0 or strike <= 0 or time_to_expiry_days <= 0:
        return 0
    
    # Convert days to years
    T = time_to_expiry_days / DAYS_IN_YEAR
    
    # Calculate d1
    try:
        d1 = (math.log(spot_price / strike) + (RISK_FREE_RATE + (volatility ** 2) / 2) * T) / (volatility * math.sqrt(T))
        
        # Gamma = (1 / (S * σ * √(2π * T))) * e^(-d1²/2)
        gamma = (1 / (spot_price * volatility * math.sqrt(2 * math.pi * T))) * math.exp(-(d1 ** 2) / 2)
        
        return gamma
    except (ValueError, ZeroDivisionError):
        return 0


def get_gamma_levels():
    """
    Calculate gamma for all strikes and identify gamma walls
    
    Returns:
        dict: {strike: {gamma, total_gamma, is_wall}}
    """
    from orderflow.option_flow import get_options_chain
    from core.state_manager import get_state
    
    chain = get_options_chain()
    nifty_state = get_state('nifty')
    spot_price = nifty_state.get('ltp', 0)
    
    if spot_price <= 0:
        return {}
    
    # Get expiry info
    options_meta = get_state('options_meta') or {}
    expiry_str = options_meta.get('expiry', '')
    
    # Calculate days to expiry (rough estimate)
    # TODO: Parse expiry date properly
    time_to_expiry = 7  # Default to 1 week
    
    gamma_map = {}
    
    for strike_info in chain:
        strike = strike_info['strike']
        ce_oi = strike_info.get('ce_oi', 0)
        pe_oi = strike_info.get('pe_oi', 0)
        
        # Calculate gamma for CE and PE
        ce_gamma = calculate_gamma(spot_price, strike, time_to_expiry, option_type='CE')
        pe_gamma = calculate_gamma(spot_price, strike, time_to_expiry, option_type='PE')
        
        # Total gamma = (CE gamma × CE OI) + (PE gamma × PE OI)
        total_gamma = (ce_gamma * ce_oi) + (pe_gamma * pe_oi)
        
        gamma_map[strike] = {
            'ce_gamma': round(ce_gamma, 6),
            'pe_gamma': round(pe_gamma, 6),
            'total_gamma': round(total_gamma, 2),
            'is_wall': False
        }
    
    # Identify gamma walls (top 3 highest total gamma)
    sorted_strikes = sorted(gamma_map.items(), key=lambda x: x[1]['total_gamma'], reverse=True)
    
    for i, (strike, data) in enumerate(sorted_strikes[:3]):
        gamma_map[strike]['is_wall'] = True
    
    return gamma_map


def get_top_gamma_walls(count=3):
    """
    Get top gamma walls (support/resistance levels)
    
    Returns:
        list: [{strike, total_gamma, distance_from_spot}]
    """
    from core.state_manager import get_state
    
    gamma_levels = get_gamma_levels()
    nifty_state = get_state('nifty')
    spot_price = nifty_state.get('ltp', 0)
    
    walls = []
    for strike, data in gamma_levels.items():
        if data['is_wall']:
            walls.append({
                'strike': strike,
                'total_gamma': data['total_gamma'],
                'distance': round(spot_price - strike, 2) if spot_price > 0 else 0
            })
    
    # Sort by proximity to current price
    walls.sort(key=lambda x: abs(x['distance']))
    
    return walls[:count]
