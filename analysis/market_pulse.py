"""
Market Pulse — detect unusual activity across options, futures, and stocks.
Generates ranked alerts for dashboard display.
"""

import logging
import time
from collections import deque
from core.state_manager import get_state

logger = logging.getLogger(__name__)

# Rolling history for anomaly detection
_history = {
    'options': {},       # {instrument_key: deque of {ltp, volume, oi, bid, ask, ts}}
    'stocks': {},        # {instrument_key: deque of {ltp, volume, pct_change, ts}}
    'futures': deque(maxlen=60),  # deque of {oi, ltp, premium, ts}
}

# Alert state
_alerts = []
HISTORY_SIZE = 120  # ~2 minutes of data at 1 tick/sec


def record_option_tick(instrument_key, tick):
    """Record option tick for anomaly detection"""
    if instrument_key not in _history['options']:
        _history['options'][instrument_key] = deque(maxlen=HISTORY_SIZE)
    
    _history['options'][instrument_key].append({
        'ltp': tick.get('ltp', 0),
        'volume': tick.get('volume', 0),
        'oi': tick.get('oi', 0),
        'bid': tick.get('bid', 0),
        'ask': tick.get('ask', 0),
        'ts': time.time(),
    })


def record_stock_tick(instrument_key, tick):
    """Record stock tick for anomaly detection"""
    if instrument_key not in _history['stocks']:
        _history['stocks'][instrument_key] = deque(maxlen=HISTORY_SIZE)
    
    _history['stocks'][instrument_key].append({
        'ltp': tick.get('ltp', 0),
        'volume': tick.get('volume', 0),
        'pct_change': tick.get('pct_change', 0),
        'ts': time.time(),
    })


def record_futures_tick(tick):
    """Record futures tick for anomaly detection"""
    _history['futures'].append({
        'oi': tick.get('oi', 0),
        'ltp': tick.get('ltp', 0),
        'premium': tick.get('premium', 0),
        'ts': time.time(),
    })


def analyze_market_pulse():
    """
    Scan all tracked instruments for unusual activity.
    
    Returns:
        list of alert dicts: {type, severity, instrument, message, value, ts}
        Sorted by severity (ALERT > WATCH > INFO)
    """
    alerts = []
    now = time.time()
    
    # Import strike mapping
    try:
        from orderflow.option_flow import _key_to_strike
    except ImportError:
        _key_to_strike = {}
    
    # ── OPTIONS: Check for bid/ask spread changes and OI spikes ──
    for key, history in _history['options'].items():
        if len(history) < 5:
            continue
        
        strike_info = _key_to_strike.get(key, {})
        strike = strike_info.get('strike', '?')
        opt_type = strike_info.get('type', '?')
        label = f"{strike} {opt_type}"
        
        recent = list(history)[-5:]
        older = list(history)[:-5] if len(history) > 10 else recent
        
        # Bid/Ask spread change
        if recent[-1]['bid'] > 0 and recent[-1]['ask'] > 0:
            current_spread = recent[-1]['ask'] - recent[-1]['bid']
            
            if older and older[0]['bid'] > 0 and older[0]['ask'] > 0:
                old_spread = older[0]['ask'] - older[0]['bid']
                if old_spread > 0:
                    spread_change_pct = ((current_spread - old_spread) / old_spread) * 100
                    
                    if abs(spread_change_pct) > 30:
                        alerts.append({
                            'type': 'OPTIONS',
                            'severity': 'ALERT' if abs(spread_change_pct) > 50 else 'WATCH',
                            'instrument': label,
                            'message': f"Bid-Ask spread {'widening' if spread_change_pct > 0 else 'narrowing'} {abs(spread_change_pct):.0f}%",
                            'value': f"Spread: {current_spread:.2f}",
                            'ts': now,
                        })
        
        # Bid surging (ask vs bid imbalance changing)
        if recent[-1]['bid'] > 0:
            avg_bid_recent = sum(t['bid'] for t in recent) / len(recent)
            avg_bid_older = sum(t['bid'] for t in older) / len(older) if older else avg_bid_recent
            
            if avg_bid_older > 0:
                bid_change_pct = ((avg_bid_recent - avg_bid_older) / avg_bid_older) * 100
                if abs(bid_change_pct) > 20:
                    alerts.append({
                        'type': 'OPTIONS',
                        'severity': 'ALERT' if abs(bid_change_pct) > 40 else 'WATCH',
                        'instrument': label,
                        'message': f"Bid {'surging' if bid_change_pct > 0 else 'dropping'} {abs(bid_change_pct):.0f}%",
                        'value': f"Bid: {recent[-1]['bid']:.2f}",
                        'ts': now,
                    })
        
        # OI spike
        if recent[-1]['oi'] > 0 and len(older) > 0 and older[0]['oi'] > 0:
            oi_change = recent[-1]['oi'] - older[0]['oi']
            oi_change_pct = (oi_change / older[0]['oi']) * 100 if older[0]['oi'] > 0 else 0
            
            if abs(oi_change_pct) > 5:
                alerts.append({
                    'type': 'OPTIONS',
                    'severity': 'ALERT' if abs(oi_change_pct) > 15 else 'WATCH',
                    'instrument': label,
                    'message': f"OI {'added' if oi_change > 0 else 'shed'} {abs(oi_change_pct):.1f}%",
                    'value': f"OI: {recent[-1]['oi']:,.0f} ({'+' if oi_change > 0 else ''}{oi_change:,.0f})",
                    'ts': now,
                })
        
        # LTP spike (sudden price move)
        if recent[-1]['ltp'] > 0 and len(older) > 0 and older[0]['ltp'] > 0:
            ltp_change_pct = ((recent[-1]['ltp'] - older[0]['ltp']) / older[0]['ltp']) * 100
            if abs(ltp_change_pct) > 5:
                alerts.append({
                    'type': 'OPTIONS',
                    'severity': 'ALERT' if abs(ltp_change_pct) > 15 else 'WATCH',
                    'instrument': label,
                    'message': f"Premium {'surging' if ltp_change_pct > 0 else 'crashing'} {abs(ltp_change_pct):.1f}%",
                    'value': f"LTP: {recent[-1]['ltp']:.2f}",
                    'ts': now,
                })
    
    # ── STOCKS: Unusual moves ──
    state = get_state('heavy_stocks')
    if state:
        stock_list = []
        for key, s in state.items():
            pct = abs(s.get('pct_change', 0))
            name = s.get('name', key)
            vol = s.get('volume', 0)
            flow = s.get('flow_score', 0)
            
            if pct > 0.5:
                severity = 'ALERT' if pct > 1.5 else 'WATCH'
                direction = 'up' if s.get('pct_change', 0) > 0 else 'down'
                alerts.append({
                    'type': 'STOCKS',
                    'severity': severity,
                    'instrument': name,
                    'message': f"Moving {direction} {pct:.2f}%",
                    'value': f"LTP: {s.get('ltp', 0):.2f}" + (f" | Vol: {vol:,}" if vol > 0 else ""),
                    'ts': now,
                })
            
            if abs(flow) > 50:
                alerts.append({
                    'type': 'STOCKS',
                    'severity': 'WATCH',
                    'instrument': name,
                    'message': f"Flow score: {flow:+.0f} ({'buy' if flow > 0 else 'sell'} pressure)",
                    'value': f"LTP: {s.get('ltp', 0):.2f}",
                    'ts': now,
                })
    
    # ── FUTURES: OI and premium unusual ──
    futures_state = get_state('futures')
    if futures_state:
        oi_change = futures_state.get('oi_change', 0)
        premium = futures_state.get('premium', 0)
        
        if abs(oi_change) > 100000:
            alerts.append({
                'type': 'FUTURES',
                'severity': 'ALERT',
                'instrument': 'NIFTY FUT',
                'message': f"Large OI {'buildup' if oi_change > 0 else 'unwinding'}: {oi_change:+,.0f}",
                'value': f"Total OI: {futures_state.get('oi', 0):,.0f}",
                'ts': now,
            })
        
        if abs(premium) > 80:
            alerts.append({
                'type': 'FUTURES',
                'severity': 'WATCH',
                'instrument': 'NIFTY FUT',
                'message': f"High {'premium' if premium > 0 else 'discount'}: {premium:+.1f} pts",
                'value': f"Fut LTP: {futures_state.get('ltp', 0):.2f}",
                'ts': now,
            })
    
    # Sort by severity
    severity_order = {'ALERT': 0, 'WATCH': 1, 'INFO': 2}
    alerts.sort(key=lambda a: severity_order.get(a['severity'], 3))
    
    # Keep top 10
    _alerts.clear()
    _alerts.extend(alerts[:10])
    
    return _alerts


def get_market_pulse():
    """Get current market pulse alerts"""
    return list(_alerts)
