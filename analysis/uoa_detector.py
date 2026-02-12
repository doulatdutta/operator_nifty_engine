"""
Unusual Options Activity (UOA) Detector — Identify large trades that signal operator entry
"""

import logging
import time
from collections import defaultdict, deque

logger = logging.getLogger(__name__)

# Volume history per strike: {instrument_key: deque of {volume, timestamp}}
_volume_history = defaultdict(lambda: deque(maxlen=1440))  # 24 hours of 1-min data

# 5-day average volume (simulated for now, will be calculated from historical data)
_avg_volume_5d = defaultdict(lambda: 1000)  # Default baseline


def record_volume(instrument_key, volume):
    """Record volume for a strike"""
    _volume_history[instrument_key].append({
        'volume': volume,
        'ts': time.time()
    })


def detect_unusual_activity():
    """
    Detect unusual options activity (volume > 3× average)
    
    Returns:
        list: [{strike, type, volume, avg_volume, multiplier, conviction, severity}]
    """
    from orderflow.option_flow import get_options_chain, _key_to_strike
    
    chain = get_options_chain()
    uoa_list = []
    
    for strike_info in chain:
        ce_key = strike_info.get('ce_key')
        pe_key = strike_info.get('pe_key')
        ce_vol = strike_info.get('ce_volume', 0)
        pe_vol = strike_info.get('pe_volume', 0)
        ce_ltp = strike_info.get('ce_ltp', 0)
        pe_ltp = strike_info.get('pe_ltp', 0)
        strike = strike_info['strike']
        
        # Check CE
        if ce_key and ce_vol > 0:
            avg_vol = _avg_volume_5d.get(ce_key, 1000)
            multiplier = ce_vol / avg_vol if avg_vol > 0 else 0
            
            if multiplier >= 3:
                conviction = ce_vol * ce_ltp  # Volume × Premium = conviction score
                severity = 'ALERT' if multiplier >= 5 else 'WATCH'
                
                uoa_list.append({
                    'strike': strike,
                    'type': 'CE',
                    'volume': ce_vol,
                    'avg_volume': avg_vol,
                    'multiplier': round(multiplier, 2),
                    'conviction': round(conviction, 0),
                    'severity': severity,
                    'action': 'CALL BUYING' if ce_ltp > 0 else 'CALL WRITING'
                })
        
        # Check PE
        if pe_key and pe_vol > 0:
            avg_vol = _avg_volume_5d.get(pe_key, 1000)
            multiplier = pe_vol / avg_vol if avg_vol > 0 else 0
            
            if multiplier >= 3:
                conviction = pe_vol * pe_ltp
                severity = 'ALERT' if multiplier >= 5 else 'WATCH'
                
                uoa_list.append({
                    'strike': strike,
                    'type': 'PE',
                    'volume': pe_vol,
                    'avg_volume': avg_vol,
                    'multiplier': round(multiplier, 2),
                    'conviction': round(conviction, 0),
                    'severity': severity,
                    'action': 'PUT BUYING' if pe_ltp > 0 else 'PUT WRITING'
                })
    
    # Sort by conviction score (highest first)
    uoa_list.sort(key=lambda x: x['conviction'], reverse=True)
    
    return uoa_list[:10]  # Top 10


def get_recent_uoa(count=5):
    """Get recent unusual options activity"""
    uoa = detect_unusual_activity()
    return uoa[:count]
