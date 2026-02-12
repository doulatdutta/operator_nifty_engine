"""
Upstox instrument master — downloads daily and resolves FO instrument keys
"""
import logging
import json
import gzip
import os
import time
from datetime import datetime
import requests

logger = logging.getLogger(__name__)

# Cache
_instrument_cache = None
_cache_time = 0
CACHE_TTL = 3600  # Refresh every hour

# File cache
CACHE_FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data', 'instruments.json')

NSE_INSTRUMENTS_URL = "https://assets.upstox.com/market-quote/instruments/exchange/NSE.json.gz"


def _ensure_data_dir():
    """Ensure data directory exists"""
    data_dir = os.path.dirname(CACHE_FILE)
    if not os.path.exists(data_dir):
        os.makedirs(data_dir)


def load_instruments():
    """Download and cache instrument master from Upstox"""
    global _instrument_cache, _cache_time
    
    # Return cached if fresh
    if _instrument_cache and (time.time() - _cache_time) < CACHE_TTL:
        return _instrument_cache
    
    # Try file cache first
    _ensure_data_dir()
    if os.path.exists(CACHE_FILE):
        file_age = time.time() - os.path.getmtime(CACHE_FILE)
        if file_age < CACHE_TTL:
            try:
                with open(CACHE_FILE, 'r') as f:
                    _instrument_cache = json.load(f)
                _cache_time = time.time()
                logger.info(f"Loaded {len(_instrument_cache)} instruments from file cache")
                return _instrument_cache
            except Exception:
                pass
    
    # Download fresh
    try:
        logger.info("Downloading instrument master from Upstox...")
        r = requests.get(NSE_INSTRUMENTS_URL, timeout=30)
        if r.status_code == 200:
            data = gzip.decompress(r.content)
            _instrument_cache = json.loads(data)
            _cache_time = time.time()
            
            # Save to file
            with open(CACHE_FILE, 'w') as f:
                json.dump(_instrument_cache, f)
            
            logger.info(f"Downloaded {len(_instrument_cache)} instruments")
            return _instrument_cache
        else:
            logger.error(f"Instrument download failed: {r.status_code}")
    except Exception as e:
        logger.error(f"Instrument download error: {e}")
    
    return _instrument_cache or []


def get_nifty_futures_key():
    """Get the nearest NIFTY futures instrument key"""
    instruments = load_instruments()
    now_ms = int(time.time() * 1000)
    
    futures = [i for i in instruments 
               if i.get('underlying_symbol') == 'NIFTY'
               and i.get('instrument_type') == 'FUT'
               and i.get('name') == 'NIFTY'
               and i.get('expiry', 0) >= now_ms]
    
    if not futures:
        logger.warning("No NIFTY futures found")
        return None
    
    # Sort by expiry (nearest first)
    futures.sort(key=lambda x: x.get('expiry', 0))
    nearest = futures[0]
    
    logger.info(f"NIFTY futures: {nearest['instrument_key']} ({nearest['trading_symbol']})")
    return nearest['instrument_key']


def get_nifty_option_keys(spot_price, num_strikes=5):
    """
    Get NIFTY option instrument keys for ATM ± num_strikes
    
    Args:
        spot_price: Current NIFTY spot price
        num_strikes: Number of strikes above and below ATM
        
    Returns:
        dict with 'calls', 'puts', 'atm_strike', 'strikes'
    """
    instruments = load_instruments()
    now_ms = int(time.time() * 1000)
    
    # Find NIFTY options with nearest weekly expiry
    nifty_options = [i for i in instruments
                     if i.get('underlying_symbol') == 'NIFTY'
                     and i.get('name') == 'NIFTY'
                     and i.get('instrument_type') in ('CE', 'PE')
                     and i.get('expiry', 0) >= now_ms]
    
    if not nifty_options:
        logger.warning("No NIFTY options found")
        return {'calls': [], 'puts': [], 'atm_strike': 0, 'strikes': []}
    
    # Get nearest expiry
    expiries = sorted(set(i['expiry'] for i in nifty_options))
    nearest_expiry = expiries[0] if expiries else None
    
    if not nearest_expiry:
        return {'calls': [], 'puts': [], 'atm_strike': 0, 'strikes': []}
    
    # Filter to nearest expiry only
    weekly_options = [i for i in nifty_options if i['expiry'] == nearest_expiry]
    
    # Calculate ATM strike
    atm_strike = round(spot_price / 50) * 50
    
    # Generate target strikes
    strikes = [atm_strike + (i * 50) for i in range(-num_strikes, num_strikes + 1)]
    
    # Find matching instrument keys
    calls = []
    puts = []
    strike_map = {}  # strike -> {ce_key, pe_key, ce_symbol, pe_symbol}
    
    for opt in weekly_options:
        strike = opt.get('strike_price', 0)
        if isinstance(strike, str):
            try:
                strike = float(strike)
            except:
                continue
        
        if strike in strikes:
            key = opt['instrument_key']
            symbol = opt.get('trading_symbol', '')
            opt_type = opt.get('instrument_type', '')
            
            if strike not in strike_map:
                strike_map[strike] = {}
            
            if opt_type == 'CE':
                calls.append(key)
                strike_map[strike]['ce_key'] = key
                strike_map[strike]['ce_symbol'] = symbol
            elif opt_type == 'PE':
                puts.append(key)
                strike_map[strike]['pe_key'] = key
                strike_map[strike]['pe_symbol'] = symbol
    
    expiry_date = datetime.fromtimestamp(nearest_expiry / 1000).strftime('%d %b %Y')
    logger.info(f"Found {len(calls)} CE + {len(puts)} PE options for expiry {expiry_date}, ATM={atm_strike}")
    
    return {
        'calls': calls,
        'puts': puts,
        'atm_strike': atm_strike,
        'strikes': sorted(strikes),
        'strike_map': strike_map,
        'expiry': expiry_date,
    }


def get_option_strike_info(instrument_key):
    """Get strike price and type for an option instrument key"""
    instruments = load_instruments()
    for i in instruments:
        if i.get('instrument_key') == instrument_key:
            return {
                'strike': i.get('strike_price', 0),
                'type': i.get('instrument_type', ''),
                'symbol': i.get('trading_symbol', ''),
            }
    return None
