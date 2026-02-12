"""
Operator NIFTY Engine - Main Entry Point
Detects operator activity in NIFTY and suggests options trades
"""

import logging
import time
import os
from datetime import datetime
import threading
from config import settings
from config.instrument_master import load_instruments, get_nifty_futures_key, get_nifty_option_keys
from feeds.upstox_ws import start_websocket, stop_websocket, subscribe_symbols
from core.state_manager import get_state, update_state
from analysis.operator_intent import calculate_operator_intent
from analysis.market_pulse import analyze_market_pulse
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

# Track subscription state
_options_subscribed = False
_futures_subscribed = False
_option_strike_map = {}


def get_option_strike_map():
    """Returns the current option strike map for dashboard use"""
    return _option_strike_map


def _subscribe_derivatives():
    """Subscribe to NIFTY futures and ATM options once spot price is known"""
    global _options_subscribed, _futures_subscribed, _option_strike_map
    
    if _options_subscribed and _futures_subscribed:
        return
    
    state = get_state('nifty')
    ltp = state.get('ltp', 0)
    if ltp <= 0:
        return
    
    new_symbols = []
    
    # Subscribe futures
    if not _futures_subscribed:
        fut_key = get_nifty_futures_key()
        if fut_key:
            new_symbols.append(fut_key)
            _futures_subscribed = True
            from feeds.feed_router import register_futures_key
            register_futures_key(fut_key)
            logger.info(f"Futures key: {fut_key}")
    
    # Subscribe ATM +-5 options
    if not _options_subscribed:
        option_data = get_nifty_option_keys(ltp, num_strikes=5)
        if option_data['calls'] or option_data['puts']:
            new_symbols.extend(option_data['calls'])
            new_symbols.extend(option_data['puts'])
            _option_strike_map = option_data.get('strike_map', {})
            
            from orderflow.option_flow import register_option_keys
            register_option_keys(_option_strike_map)
            
            from feeds.feed_router import register_option_key
            for k in option_data['calls'] + option_data['puts']:
                register_option_key(k)
            
            update_state('options_meta', {
                'atm_strike': option_data['atm_strike'],
                'strikes': option_data['strikes'],
                'expiry': option_data['expiry'],
                'strike_map': {str(int(k)): v for k, v in _option_strike_map.items()},
            })
            
            _options_subscribed = True
            logger.info(f"Subscribing {len(option_data['calls'])} CE + {len(option_data['puts'])} PE, ATM={option_data['atm_strike']}, expiry={option_data['expiry']}")
    
    if new_symbols:
        subscribe_symbols(new_symbols)


def _init_historical_db():
    """Initialize DuckDB and fetch historical data"""
    try:
        from data.historical_db import get_connection, fetch_historical_data, get_db_stats
        from config.upstox_config import ACCESS_TOKEN
        
        conn = get_connection()
        logger.info("DuckDB initialized")
        
        # Fetch missing daily data
        fetch_historical_data(ACCESS_TOKEN, days=365)
        
        stats = get_db_stats()
        logger.info(f"Historical DB: {stats['daily_candles']} daily candles ({stats['date_range']})")
    except Exception as e:
        logger.error(f"Historical DB init error: {e}")


def _persist_candles_loop():
    """Persist live candles to DuckDB periodically"""
    from core.candle_builder import get_candles
    from data.historical_db import store_intraday_candle
    
    last_stored = set()
    
    while True:
        try:
            time.sleep(60)  # Every minute
            candles = get_candles('NSE_INDEX|Nifty 50', timeframe='1min', count=5)
            for c in candles:
                ts = c.get('timestamp', '')
                if ts and ts not in last_stored:
                    store_intraday_candle(ts, c['open'], c['high'], c['low'], c['close'], c.get('volume', 0))
                    last_stored.add(ts)
                    if len(last_stored) > 500:
                        last_stored = set(list(last_stored)[-200:])
        except Exception as e:
            logger.debug(f"Candle persist error: {e}")


def analysis_loop():
    """Periodic analysis -- runs every 3 seconds"""
    while True:
        try:
            time.sleep(3)
            _subscribe_derivatives()
            calculate_operator_intent()
            generate_verdict()
            analyze_market_pulse()
            
            # Record OI snapshot for heatmap
            from orderflow.option_flow import get_options_chain
            from analysis.oi_heatmap import record_oi_snapshot
            chain = get_options_chain()
            record_oi_snapshot(chain)
            
        except Exception as e:
            logger.error(f"Analysis loop error: {e}")


def main():
    """Main entry point"""
    logger.info(f"Starting {settings.APP_NAME} v{settings.VERSION}")
    update_state('system', {'status': 'RUNNING'})

    # Pre-load instrument master
    logger.info("Loading instrument master...")
    instruments = load_instruments()
    logger.info(f"Loaded {len(instruments)} instruments")

    # Initialize historical DB in background
    db_thread = threading.Thread(target=_init_historical_db, daemon=True)
    db_thread.start()
    
    # Start candle persistence in background
    persist_thread = threading.Thread(target=_persist_candles_loop, daemon=True)
    persist_thread.start()

    # Get initial symbols (spot + stocks)
    from config.symbols import NIFTY_SPOT, HEAVYWEIGHT_STOCKS
    all_symbols = [NIFTY_SPOT] + HEAVYWEIGHT_STOCKS
    logger.info(f"Initial subscription: {len(all_symbols)} symbols")
    
    # Start WebSocket feed
    start_websocket(all_symbols)

    # Start dashboard
    dash_thread = threading.Thread(target=run_dashboard, daemon=True)
    dash_thread.start()

    # Start analysis loop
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
            
            stock_summary = ""
            if stocks:
                top = sorted(stocks.items(), key=lambda x: abs(x[1].get('pct_change', 0)), reverse=True)[:3]
                stock_summary = " | ".join([f"{v.get('name', k.split('|')[1])}: {v.get('pct_change', 0):+.1f}%" for k, v in top])
            
            logger.info(
                f"NIFTY: {nifty['ltp']:.1f} ({nifty.get('pct_change', 0):+.2f}%) | "
                f"Fut: {futures['ltp']:.1f} (P:{futures.get('premium', 0):+.1f}) | "
                f"Bias: {bias['direction']} ({bias['confidence']:.0f}%) | "
                f"Signal: {signal['action']} | {stock_summary}"
            )
            
    except Exception as e: # Catch any other unexpected exceptions in the main loop
        logger.error(f"Main loop error: {e}")
    finally:
        logger.info("Shutting down services...")
        # Placeholder for stop_websocket
        def stop_websocket(): logger.info("Stopping websocket.")
        stop_websocket()
        # Ensure all threads have a chance to finish if they check _shutdown flag
        # For daemon threads, they will exit when main thread exits.
        # For non-daemon threads, you might need to join them.
        # Here, all are daemon, so they will terminate.


if __name__ == '__main__':
    main()
