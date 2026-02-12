
import sys
import os
import logging

# Add project root to path
sys.path.append(os.getcwd())

from core.state_manager import get_state, update_state, reset_state
from orderflow.stock_flow import update_stock_flow, compute_heavyweight_score, STOCK_FLOW
from analysis.operator_intent import calculate_operator_intent
from confirmation.structure_confirm import detect_structure
from confirmation.entry_gate import confirmation_gate
from dashboard.verdict_engine import generate_verdict

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("TEST")

def run_test():
    logger.info("Starting Core Logic Verification...")
    
    # 1. Simulate Stock Flow
    logger.info("1. Testing Stock Flow...")
    # Simulate aggressive buying in Reliance
    ticks = [
        {'instrument_token': 'RELIANCE', 'ltp': 2400, 'volume': 1000},
        {'instrument_token': 'RELIANCE', 'ltp': 2405, 'volume': 5000}, # Buy
        {'instrument_token': 'RELIANCE', 'ltp': 2410, 'volume': 5000}, # Buy
    ]
    
    for tick in ticks:
        update_stock_flow(tick)
        
    score_data = compute_heavyweight_score()
    logger.info(f"Stock Score: {score_data}")
    
    assert score_data['bias'] == 'BULLISH', f"Expected BULLISH, got {score_data['bias']}"
    assert score_data['score'] > 20, "Score should be positive and significant"
    
    
    # 2. Test Operator Intent
    logger.info("2. Testing Operator Intent...")
    intent = calculate_operator_intent()
    logger.info(f"Operator Intent: {intent}")
    
    assert intent['direction'] == 'BULLISH', f"Expected BULLISH, got {intent['direction']}"
    
    
    # 3. Test Structure Confirmation
    logger.info("3. Testing Structure Confirmation...")
    # Simulate Bullish Structure (Higher Highs, Higher Lows)
    candles = [
        {'open': 100, 'high': 110, 'low': 90, 'close': 105},
        {'open': 105, 'high': 115, 'low': 100, 'close': 112},
        {'open': 112, 'high': 120, 'low': 108, 'close': 118}
    ]
    
    structure_bullish = detect_structure(candles, 'BULLISH')
    logger.info(f"Structure Bullish detected: {structure_bullish}")
    
    assert structure_bullish == True, "Should match bullish structure"
    
    
    # 4. Test Entry Gate
    logger.info("4. Testing Entry Gate...")
    # Intent is Bullish, Structure is OK, Confidence is likely not high enough (needs > 70)
    # Heavyweight score approx: 
    # Reliance: (10000 / 11000) * 100 = ~90 flow score
    # 1 stock only = avg 90.
    # Intent calculation: Stock(90) * 0.5 + Opt(0) + Index(0) = 45 score.
    # Confidence = 45.
    
    # Let's manually inject high confidence for testing gate logic
    intent['confidence'] = 80
    
    is_confirmed = confirmation_gate(intent, structure_bullish, volume_ok=True)
    logger.info(f"Gate confirmed: {is_confirmed}")
    
    assert is_confirmed == True, "Gate should open with valid inputs"
    
    
    # 5. Test Verdict
    logger.info("5. Testing Verdict Engine...")
    # Set NIFTY LTP for strike selection
    update_state('nifty', {'ltp': 24150})
    
    verdict = generate_verdict()
    logger.info(f"Verdict: {verdict}")
    
    assert verdict['action'] == 'BUY CE', f"Expected BUY CE, got {verdict['action']}"
    assert verdict['strike'] == '24150 CE', f"Expected 24150 CE, got {verdict['strike']}"
    
    logger.info("✅ All Tests Passed Successfully")

if __name__ == "__main__":
    run_test()
