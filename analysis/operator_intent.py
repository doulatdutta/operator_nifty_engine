"""Operator intent scoring — detects when operators enter the market"""
import logging
from core.state_manager import update_state, get_state
from orderflow.stock_flow import compute_heavyweight_score
from orderflow.option_flow import get_option_pressure
from orderflow.futures_flow import get_futures_signal

logger = logging.getLogger(__name__)


def calculate_operator_intent():
    """
    Calculate operator bias and confidence based on weighted signals.
    
    Detects operator entry by combining:
    1. Heavyweight stock flow (40%) — are big stocks being bought/sold together?
    2. Options pressure via PCR (30%) — are operators writing puts (bullish) or calls (bearish)?
    3. Futures OI analysis (30%) — long buildup vs short buildup?
    
    Updates GLOBAL_STATE['operator_bias'].
    """
    try:
        # 1. Heavyweight Stock Flow (40% weight)
        stock_data = compute_heavyweight_score()
        stock_score = stock_data['score']
        stock_bias = stock_data['bias']
        
        if stock_bias == 'BEARISH':
            stock_score = -stock_score
        elif stock_bias in ('NEUTRAL', 'MIXED'):
            stock_score = 0

        # 2. Options Pressure (30% weight)
        options_data = get_option_pressure()
        options_score = options_data['score']  # -100 to +100

        # 3. Futures Signal (30% weight)
        futures_data = get_futures_signal()
        futures_score = futures_data['score']  # -100 to +100
        futures_signal = futures_data['signal']

        # Weighted Aggregate Score (-100 to +100)
        final_raw_score = (stock_score * 0.4) + (options_score * 0.3) + (futures_score * 0.3)
        
        # Determine Bias and Confidence
        final_bias = 'NEUTRAL'
        confidence = min(abs(final_raw_score), 100)
        
        if final_raw_score > 15:
            final_bias = 'BULLISH'
        elif final_raw_score < -15:
            final_bias = 'BEARISH'
            
        # Build reasoning
        reasoning = []
        
        # Stock flow reasoning
        if stock_data['aligned_count'] > 0:
            reasoning.append(f"Heavyweights: {stock_bias} ({stock_data['aligned_count']}/5 aligned, {stock_data['score']}%)")
        else:
            reasoning.append(f"Heavyweights: NEUTRAL")
        
        # Options reasoning
        pcr_text = f"PCR: {options_data['pcr_oi']}"
        if options_score > 30:
            reasoning.append(f"Options: BULLISH ({pcr_text}, put writing dominant)")
        elif options_score < -30:
            reasoning.append(f"Options: BEARISH ({pcr_text}, call writing dominant)")
        else:
            reasoning.append(f"Options: NEUTRAL ({pcr_text})")
        
        # Futures reasoning
        reasoning.append(f"Futures: {futures_signal} (OI Chg: {futures_data['oi_change']:+}, Premium: {futures_data['premium']:+.1f})")
        
        # Update State
        bias_state = {
            'direction': final_bias,
            'confidence': round(confidence, 2),
            'reasoning': reasoning
        }
        
        update_state('operator_bias', bias_state)
        
        # Also update options summary into state
        update_state('options_summary', {
            'call_volume': options_data['call_volume'],
            'put_volume': options_data['put_volume'],
            'call_oi': options_data['call_oi'],
            'put_oi': options_data['put_oi'],
            'pcr_oi': options_data['pcr_oi'],
        })
        
        return bias_state

    except Exception as e:
        logger.error(f"Error calculating operator intent: {e}")
        return {'direction': 'NEUTRAL', 'confidence': 0, 'reasoning': ['Error']}
