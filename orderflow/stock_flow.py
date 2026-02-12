"""Stock order flow analysis — tracks buy/sell pressure for heavyweight stocks"""
import logging
from core.state_manager import update_state
from config.symbols import get_stock_name

logger = logging.getLogger(__name__)

# Internal state for stock flow
STOCK_FLOW = {}


def update_stock_flow(tick):
    """
    Update stock order flow metrics using tick data.
    
    Args:
        tick (dict): Tick data with instrument_key, ltp, volume, etc.
    """
    instrument = tick.get('instrument_key')
    if not instrument:
        return

    ltp = tick.get('ltp', 0)
    volume = tick.get('volume', 0)

    # Initialize if not exists
    if instrument not in STOCK_FLOW:
        STOCK_FLOW[instrument] = {
            'buy_volume': 0,
            'sell_volume': 0,
            'delta': 0,
            'flow_score': 0,
            'last_price': ltp,
            'open_price': ltp,     # First tick price (proxy for prev close)
            'high': ltp,
            'low': ltp,
            'total_volume': 0,
        }

    stock_data = STOCK_FLOW[instrument]
    
    # Track high/low
    if ltp > stock_data['high']:
        stock_data['high'] = ltp
    if ltp < stock_data['low']:
        stock_data['low'] = ltp

    # Track cumulative volume
    if volume > stock_data['total_volume']:
        vol_delta = volume - stock_data['total_volume']
        stock_data['total_volume'] = volume
    else:
        vol_delta = 0

    # Tick direction logic — if price went up, attribute volume to buyers
    if ltp > stock_data['last_price']:
        stock_data['buy_volume'] += vol_delta if vol_delta else 1
    elif ltp < stock_data['last_price']:
        stock_data['sell_volume'] += vol_delta if vol_delta else 1

    stock_data['last_price'] = ltp

    # Calculate Delta (buy - sell)
    stock_data['delta'] = stock_data['buy_volume'] - stock_data['sell_volume']

    # Calculate Flow Score (-100 to +100)
    total_vol = stock_data['buy_volume'] + stock_data['sell_volume']
    if total_vol > 0:
        raw_score = (stock_data['delta'] / total_vol) * 100
        stock_data['flow_score'] = round(raw_score, 2)

    # Price change from open
    change = ltp - stock_data['open_price']
    pct_change = (change / stock_data['open_price'] * 100) if stock_data['open_price'] > 0 else 0

    # Update global state for dashboard
    update_state('stocks', {
        'instrument_key': instrument,
        'name': get_stock_name(instrument),
        'ltp': ltp,
        'volume': stock_data['total_volume'],
        'change': round(change, 2),
        'pct_change': round(pct_change, 2),
        'flow_score': stock_data['flow_score'],
        'buy_volume': stock_data['buy_volume'],
        'sell_volume': stock_data['sell_volume'],
    })


def compute_heavyweight_score():
    """
    Aggregates flow scores from all tracked heavyweights.
    
    Returns:
        dict: {
            'aligned_count': int,
            'score': float (0-100),
            'bias': str (BULLISH/BEARISH/MIXED)
        }
    """
    if not STOCK_FLOW:
        return {'aligned_count': 0, 'score': 0, 'bias': 'NEUTRAL'}
        
    total_score = 0
    bullish_count = 0
    bearish_count = 0
    
    for instrument, data in STOCK_FLOW.items():
        score = data['flow_score']
        total_score += score
        
        if score > 20:
            bullish_count += 1
        elif score < -20:
            bearish_count += 1
            
    avg_score = total_score / len(STOCK_FLOW)
    
    bias = 'NEUTRAL'
    aligned_count = 0
    
    if bullish_count > bearish_count and avg_score > 10:
        bias = 'BULLISH'
        aligned_count = bullish_count
    elif bearish_count > bullish_count and avg_score < -10:
        bias = 'BEARISH'
        aligned_count = bearish_count
    else:
        bias = 'MIXED'
        aligned_count = max(bullish_count, bearish_count)
        
    normalized_score = abs(avg_score)
        
    return {
        'aligned_count': aligned_count,
        'score': round(normalized_score, 2),
        'bias': bias
    }


def update_index_flow(tick):
    """Update NIFTY index flow — tracks price direction"""
    pass
