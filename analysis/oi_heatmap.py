"""
OI Heatmap — Track Open Interest changes across strikes to identify operator accumulation/distribution
"""

import logging
import time
from collections import deque, defaultdict

logger = logging.getLogger(__name__)

# OI history per strike: {instrument_key: deque of {oi, timestamp}}
_oi_history = defaultdict(lambda: deque(maxlen=60))  # 60 minutes of 1-min snapshots

# Snapshot intervals
SNAPSHOT_INTERVAL = 60  # seconds
_last_snapshot = 0


def record_oi_snapshot(strike_data):
    """
    Record OI snapshot for all strikes
    
    Args:
        strike_data: dict from option_flow.get_options_chain()
    """
    global _last_snapshot
    now = time.time()
    
    # Only snapshot every 60 seconds
    if now - _last_snapshot < SNAPSHOT_INTERVAL:
        return
    
    _last_snapshot = now
    
    for strike_info in strike_data:
        ce_key = strike_info.get('ce_key')
        pe_key = strike_info.get('pe_key')
        ce_oi = strike_info.get('ce_oi', 0)
        pe_oi = strike_info.get('pe_oi', 0)
        
        if ce_key:
            _oi_history[ce_key].append({'oi': ce_oi, 'ts': now})
        if pe_key:
            _oi_history[pe_key].append({'oi': pe_oi, 'ts': now})


def get_oi_changes(strike, option_type):
    """
    Calculate OI changes over multiple timeframes
    
    Args:
        strike: strike price
        option_type: 'CE' or 'PE'
        
    Returns:
        dict: {oi_change_1m, oi_change_5m, oi_change_15m, oi_change_1h, category}
    """
    # Find the instrument key for this strike
    from orderflow.option_flow import _key_to_strike
    
    target_key = None
    for key, info in _key_to_strike.items():
        if info.get('strike') == strike and info.get('type') == option_type:
            target_key = key
            break
    
    if not target_key or target_key not in _oi_history:
        return {'oi_change_1m': 0, 'oi_change_5m': 0, 'oi_change_15m': 0, 'oi_change_1h': 0, 'category': 'neutral'}
    
    history = list(_oi_history[target_key])
    if len(history) < 2:
        return {'oi_change_1m': 0, 'oi_change_5m': 0, 'oi_change_15m': 0, 'oi_change_1h': 0, 'category': 'neutral'}
    
    current_oi = history[-1]['oi']
    now = history[-1]['ts']
    
    def calc_change(minutes_ago):
        target_ts = now - (minutes_ago * 60)
        # Find closest snapshot
        for h in reversed(history):
            if h['ts'] <= target_ts:
                old_oi = h['oi']
                if old_oi == 0:
                    return 0
                return ((current_oi - old_oi) / old_oi) * 100
        return 0
    
    oi_1m = calc_change(1)
    oi_5m = calc_change(5)
    oi_15m = calc_change(15)
    oi_1h = calc_change(60)
    
    # Categorize based on 5-min change
    category = 'neutral'
    if oi_5m > 5:
        category = 'accumulation'
    elif oi_5m < -5:
        category = 'distribution'
    
    return {
        'oi_change_1m': round(oi_1m, 2),
        'oi_change_5m': round(oi_5m, 2),
        'oi_change_15m': round(oi_15m, 2),
        'oi_change_1h': round(oi_1h, 2),
        'category': category
    }


def get_oi_heatmap():
    """
    Get OI heatmap for all tracked strikes
    
    Returns:
        dict: {strike: {ce: {changes}, pe: {changes}}}
    """
    from orderflow.option_flow import get_options_chain
    
    chain = get_options_chain()
    heatmap = {}
    
    for strike_info in chain:
        strike = strike_info['strike']
        
        ce_changes = get_oi_changes(strike, 'CE')
        pe_changes = get_oi_changes(strike, 'PE')
        
        heatmap[strike] = {
            'ce': ce_changes,
            'pe': pe_changes
        }
    
    return heatmap


def get_top_accumulation_distribution(count=3):
    """
    Get top strikes with highest accumulation/distribution
    
    Returns:
        dict: {accumulation: [{strike, type, change}], distribution: [{strike, type, change}]}
    """
    heatmap = get_oi_heatmap()
    
    all_changes = []
    for strike, data in heatmap.items():
        ce_change = data['ce']['oi_change_5m']
        pe_change = data['pe']['oi_change_5m']
        
        if ce_change != 0:
            all_changes.append({'strike': strike, 'type': 'CE', 'change': ce_change})
        if pe_change != 0:
            all_changes.append({'strike': strike, 'type': 'PE', 'change': pe_change})
    
    # Sort by absolute change
    all_changes.sort(key=lambda x: abs(x['change']), reverse=True)
    
    accumulation = [x for x in all_changes if x['change'] > 0][:count]
    distribution = [x for x in all_changes if x['change'] < 0][:count]
    
    return {
        'accumulation': accumulation,
        'distribution': distribution
    }
