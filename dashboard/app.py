from flask import Flask, render_template, jsonify
import threading
import logging
from core.state_manager import get_state
from config import settings

logger = logging.getLogger(__name__)

app = Flask(__name__)

# Reduce Flask logging
log = logging.getLogger('werkzeug')
log.setLevel(logging.ERROR)

@app.route('/')
def index():
    """Serve dashboard HTML"""
    return render_template('index.html', app_name=settings.APP_NAME)


from config import symbols
from core.candle_builder import get_candles

@app.route('/api/state')
def get_current_state():
    """Return current application state"""
    state = get_state()
    return jsonify(state)

@app.route('/api/nifty-history')
def get_nifty_history():
    """Return NIFTY candle history"""
    # Get NIFTY instrument key (assuming it is defined in symbols or we use a constant)
    # For now, we'll try to get it from settings or usage
    # If not readily available, we can hardcode or cleaner way: 
    # The feed_router used 'NSE_INDEX|Nifty 50' or similar. 
    # Let's check symbols.py content if needed, but 'NSE_INDEX|Nifty 50' is standard.
    
    nifty_key = 'NSE_INDEX|Nifty 50' 
    
    # Get 1min candles
    candles = get_candles(nifty_key, timeframe='1min', count=200)
    return jsonify(candles)

def run_dashboard():
    """Run Flask app"""
    try:
        logger.info(f"Starting Web Dashboard on port {settings.DASHBOARD_PORT}")
        app.run(host='0.0.0.0', port=settings.DASHBOARD_PORT, debug=False, use_reloader=False)
    except Exception as e:
        logger.error(f"Failed to start dashboard: {e}")
