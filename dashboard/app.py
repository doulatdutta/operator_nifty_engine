from flask import Flask, render_template, jsonify, request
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


from core.candle_builder import get_candles

@app.route('/api/state')
def get_current_state():
    """Return current application state"""
    state = get_state()
    return jsonify(state)

@app.route('/api/nifty-history')
def get_nifty_history():
    """Return NIFTY candle history — live + historical from DuckDB"""
    timeframe = request.args.get('tf', '1min')
    
    if timeframe == 'daily':
        # Always return daily candles from DuckDB
        try:
            from data.historical_db import get_daily_candles
            candles = get_daily_candles(count=365)
            return jsonify({'candles': candles, 'data_source': 'duckdb_daily'})
        except Exception as e:
            logger.error(f"Daily history error: {e}")
            return jsonify({'candles': [], 'data_source': 'error'})
    else:
        # Try live 1-min candles first
        nifty_key = 'NSE_INDEX|Nifty 50'
        candles = get_candles(nifty_key, timeframe='1min', count=500)
        
        # If no live data (market closed), fallback to DuckDB intraday
        if not candles or len(candles) == 0:
            try:
                from data.historical_db import get_intraday_candles
                from datetime import datetime, timedelta
                # Try today first, then yesterday
                today = datetime.now().strftime('%Y-%m-%d')
                candles = get_intraday_candles(session_date=today, count=500)
                
                if not candles or len(candles) == 0:
                    yesterday = (datetime.now() - timedelta(days=1)).strftime('%Y-%m-%d')
                    candles = get_intraday_candles(session_date=yesterday, count=500)
                    return jsonify({'candles': candles, 'data_source': 'duckdb_intraday_yesterday'})
                
                return jsonify({'candles': candles, 'data_source': 'duckdb_intraday_today'})
            except Exception as e:
                logger.error(f"Intraday fallback error: {e}")
                return jsonify({'candles': [], 'data_source': 'error'})
        
        return jsonify({'candles': candles, 'data_source': 'live'})

@app.route('/api/options-chain')
def get_options_chain_api():
    """Return organized options chain data"""
    from orderflow.option_flow import get_options_chain, get_option_pressure
    chain = get_options_chain()
    pressure = get_option_pressure()
    meta = get_state('options_meta') or {}
    return jsonify({
        'chain': chain,
        'atm_strike': meta.get('atm_strike', 0),
        'expiry': meta.get('expiry', ''),
        'pcr': pressure.get('pcr_oi', 1.0),
        'total_call_volume': pressure.get('call_volume', 0),
        'total_put_volume': pressure.get('put_volume', 0),
        'total_call_oi': pressure.get('call_oi', 0),
        'total_put_oi': pressure.get('put_oi', 0),
    })

@app.route('/api/market-pulse')
def get_market_pulse_api():
    """Return market pulse alerts"""
    from analysis.market_pulse import get_market_pulse
    alerts = get_market_pulse()
    return jsonify(alerts)

@app.route('/api/db-stats')
def get_db_stats_api():
    """Return DuckDB statistics"""
    try:
        from data.historical_db import get_db_stats
        return jsonify(get_db_stats())
    except Exception as e:
        return jsonify({'error': str(e)})

@app.route('/api/operator-signals')
def get_operator_signals_api():
    """Return all operator signals in one call"""
    try:
        from analysis.max_pain import get_max_pain
        from analysis.gamma_levels import get_top_gamma_walls
        from analysis.oi_heatmap import get_top_accumulation_distribution
        from analysis.uoa_detector import get_recent_uoa
        from analysis.order_flow import get_order_flow_summary
        
        return jsonify({
            'max_pain': get_max_pain(),
            'gamma_walls': get_top_gamma_walls(count=3),
            'oi_summary': get_top_accumulation_distribution(count=3),
            'recent_uoa': get_recent_uoa(count=5),
            'order_flow': get_order_flow_summary()
        })
    except Exception as e:
        logger.error(f"Operator signals error: {e}")
        return jsonify({
            'max_pain': {},
            'gamma_walls': [],
            'oi_summary': {'accumulation': [], 'distribution': []},
            'recent_uoa': [],
            'order_flow': {}
        })

@app.route('/api/oi-heatmap')
def get_oi_heatmap_api():
    """Return OI heatmap data"""
    try:
        from analysis.oi_heatmap import get_oi_heatmap
        return jsonify(get_oi_heatmap())
    except Exception as e:
        logger.error(f"OI heatmap error: {e}")
        return jsonify({})

def run_dashboard():
    """Run Flask app"""
    try:
        logger.info(f"Starting Web Dashboard on port {settings.DASHBOARD_PORT}")
        app.run(host='0.0.0.0', port=settings.DASHBOARD_PORT, debug=False, use_reloader=False)
    except Exception as e:
        logger.error(f"Failed to start dashboard: {e}")
