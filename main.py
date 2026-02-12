"""
Operator NIFTY Engine - Main Entry Point
Detects operator activity in NIFTY and suggests options trades
"""

import logging
import time
import os
from datetime import datetime
import threading
from config import settings, symbols
from config.symbols import get_atm_options, NIFTY_SPOT
from feeds.upstox_ws import start_websocket, stop_websocket, subscribe_symbols
from core.state_manager import get_state, update_state
from analysis.operator_intent import calculate_operator_intent
from dashboard.verdict_engine import generate_verdict
from dashboard.app import run_dashboard

# Ensure logs directory exists
log_dir = os.path.dirname(settings.LOG_FILE)
if log_dir and not os.path.exists(log_dir):
    os.makedirs(log_dir)

# Setup logging
logging.basicConfig(
    level=settings.LOG_LEVEL,
    format=settings.LOG_FORMAT,
    handlers=[
        logging.FileHandler(settings.LOG_FILE),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

# Track if ATM options have been subscribed
_options_subscribed = False


def _try_subscribe_options():
    """Subscribe to ATM ±5 options once spot price is known"""
    global _options_subscribed
    if _options_subscribed:
        return
    
    state = get_state('nifty')
    ltp = state.get('ltp', 0)
    if ltp <= 0:
        return
    
    try:
        options = get_atm_options(ltp)
        # Take ATM ±5 (indices 5..15 from the ±10 range)
        calls = options['calls'][5:16]
        puts = options['puts'][5:16]
        
        all_options = calls + puts
        logger.info(f"Subscribing to {len(all_options)} ATM options around strike {round(ltp/50)*50}")
        
        subscribe_symbols(all_options)
        _options_subscribed = True
        
    except Exception as e:
        logger.error(f"Failed to subscribe ATM options: {e}")


def analysis_loop():
    """Periodic analysis — runs every 3 seconds"""
    while True:
        try:
            time.sleep(3)
            
            # Try subscribing to options if not done yet
            _try_subscribe_options()
            
            # Calculate operator intent
            calculate_operator_intent()
            
            # Generate trade verdict
            generate_verdict()
            
        except Exception as e:
            logger.error(f"Analysis loop error: {e}")


def main():
    """Main entry point"""
    logger.info(f"Starting {settings.APP_NAME} v{settings.VERSION}")
    
    # Update system status
    update_state('system', {'status': 'RUNNING'})

    # Get all symbols
    all_symbols = symbols.get_all_symbols()
    logger.info(f"Subscribing to {len(all_symbols)} symbols")
    
    # Start WebSocket feed
    start_websocket(all_symbols)

    # Start dashboard in separate thread
    dash_thread = threading.Thread(target=run_dashboard, daemon=True)
    dash_thread.start()

    # Start analysis loop in separate thread
    analysis_thread = threading.Thread(target=analysis_loop, daemon=True)
    analysis_thread.start()

    try:
        while True:
            time.sleep(3)
            state = get_state()
            nifty = state['nifty']
            bias = state['operator_bias']
            signal = state['trade_signal']
            futures = state['futures']
            stocks = state['heavy_stocks']
            
            # Console status line
            stock_summary = ""
            if stocks:
                top = sorted(stocks.items(), key=lambda x: abs(x[1].get('pct_change', 0)), reverse=True)[:3]
                stock_summary = " | ".join([f"{k.split('|')[1]}: {v.get('pct_change', 0):+.1f}%" for k, v in top])
            
            logger.info(
                f"NIFTY: {nifty['ltp']:.1f} ({nifty.get('pct_change', 0):+.2f}%) | "
                f"Futures: {futures['ltp']:.1f} (OI Chg: {futures.get('oi_change', 0):+}) | "
                f"Bias: {bias['direction']} ({bias['confidence']:.0f}%) | "
                f"Signal: {signal['action']} | "
                f"{stock_summary}"
            )
            
    except KeyboardInterrupt:
        logger.info("Shutdown requested")
    finally:
        logger.info("Shutting down...")
        stop_websocket()


if __name__ == '__main__':
    main()
