"""
Order Flow Imbalance — Track bid vs ask volume to detect buying/selling pressure
Positive imbalance = buying pressure (hitting asks)
Negative imbalance = selling pressure (hitting bids)
"""

import logging
import time
from collections import defaultdict, deque

logger = logging.getLogger(__name__)

# Bid/Ask volume history per strike: {instrument_key: deque of {bid_vol, ask_vol, ts}}
_order_flow_history = defaultdict(lambda: deque(maxlen=5))  # 5-min rolling window


def record_order_flow(instrument_key, bid_vol, ask_vol):
    """
    Record bid/ask volume for order flow calculation
    
    Note: Upstox full mode provides bid/ask prices but not bid/ask volumes directly.
    We'll approximate using volume changes and bid/ask price movements.
    """
    _order_flow_history[instrument_key].append({
        'bid_vol': bid_vol,
        'ask_vol': ask_vol,
        'ts': time.time()
    })


def calculate_imbalance(instrument_key):
    """
    Calculate order flow imbalance for a strike
    
    Returns:
        dict: {bid_vol, ask_vol, imbalance, trend}
    """
    history = list(_order_flow_history.get(instrument_key, []))
    
    if len(history) == 0:
        return {'bid_vol': 0, 'ask_vol': 0, 'imbalance': 0, 'trend': 'neutral'}
    
    # Sum recent bid/ask volumes
    total_bid_vol = sum(h['bid_vol'] for h in history)
    total_ask_vol = sum(h['ask_vol'] for h in history)
    total_vol = total_bid_vol + total_ask_vol
    
    if total_vol == 0:
        imbalance = 0
    else:
        # Positive = more ask volume (buying pressure)
        # Negative = more bid volume (selling pressure)
        imbalance = ((total_ask_vol - total_bid_vol) / total_vol) * 100
    
    # Determine trend
    if imbalance > 20:
        trend = 'strong_buying'
    elif imbalance > 5:
        trend = 'buying'
    elif imbalance < -20:
        trend = 'strong_selling'
    elif imbalance < -5:
        trend = 'selling'
    else:
        trend = 'neutral'
    
    return {
        'bid_vol': total_bid_vol,
        'ask_vol': total_ask_vol,
        'imbalance': round(imbalance, 2),
        'trend': trend
    }


def get_order_flow_summary():
    """
    Get overall market order flow imbalance
    
    Returns:
        dict: {total_imbalance, direction, strength}
    """
    from orderflow.option_flow import get_options_chain
    
    chain = get_options_chain()
    
    total_bid_vol = 0
    total_ask_vol = 0
    
    for strike_info in chain:
        ce_key = strike_info.get('ce_key')
        pe_key = strike_info.get('pe_key')
        
        if ce_key:
            ce_flow = calculate_imbalance(ce_key)
            total_bid_vol += ce_flow['bid_vol']
            total_ask_vol += ce_flow['ask_vol']
        
        if pe_key:
            pe_flow = calculate_imbalance(pe_key)
            total_bid_vol += pe_flow['bid_vol']
            total_ask_vol += pe_flow['ask_vol']
    
    total_vol = total_bid_vol + total_ask_vol
    
    if total_vol == 0:
        overall_imbalance = 0
        direction = 'NEUTRAL'
        strength = 0
    else:
        overall_imbalance = ((total_ask_vol - total_bid_vol) / total_vol) * 100
        
        if overall_imbalance > 20:
            direction = 'STRONG BUYING'
            strength = min(abs(overall_imbalance), 100)
        elif overall_imbalance > 5:
            direction = 'BUYING'
            strength = min(abs(overall_imbalance), 100)
        elif overall_imbalance < -20:
            direction = 'STRONG SELLING'
            strength = min(abs(overall_imbalance), 100)
        elif overall_imbalance < -5:
            direction = 'SELLING'
            strength = min(abs(overall_imbalance), 100)
        else:
            direction = 'NEUTRAL'
            strength = 0
    
    return {
        'total_imbalance': round(overall_imbalance, 2),
        'direction': direction,
        'strength': round(strength, 2),
        'total_bid_vol': total_bid_vol,
        'total_ask_vol': total_ask_vol
    }


def get_strike_order_flow():
    """
    Get order flow for all strikes
    
    Returns:
        dict: {strike: {ce: {imbalance, trend}, pe: {imbalance, trend}}}
    """
    from orderflow.option_flow import get_options_chain
    
    chain = get_options_chain()
    flow_map = {}
    
    for strike_info in chain:
        strike = strike_info['strike']
        ce_key = strike_info.get('ce_key')
        pe_key = strike_info.get('pe_key')
        
        ce_flow = calculate_imbalance(ce_key) if ce_key else {'imbalance': 0, 'trend': 'neutral'}
        pe_flow = calculate_imbalance(pe_key) if pe_key else {'imbalance': 0, 'trend': 'neutral'}
        
        flow_map[strike] = {
            'ce': ce_flow,
            'pe': pe_flow
        }
    
    return flow_map
