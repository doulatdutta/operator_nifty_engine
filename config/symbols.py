"""
Trading symbols and instruments
Uses ISIN format required by Upstox V3 API
"""

# NIFTY Spot and Futures
NIFTY_SPOT = "NSE_INDEX|Nifty 50"
NIFTY_FUTURES = "NSE_FO|NIFTY25FEBFUT"  # Update expiry as needed (try current month)

# Heavyweight stocks — ISIN format required for V3 API
HEAVYWEIGHT_STOCKS = [
    "NSE_EQ|INE002A01018",   # RELIANCE
    "NSE_EQ|INE040A01034",   # HDFC BANK
    "NSE_EQ|INE090A01021",   # ICICI BANK
    "NSE_EQ|INE009A01021",   # INFOSYS
    "NSE_EQ|INE467B01029",   # TCS
]

# Readable name mapping
STOCK_NAMES = {
    "NSE_EQ|INE002A01018": "RELIANCE",
    "NSE_EQ|INE040A01034": "HDFCBANK",
    "NSE_EQ|INE090A01021": "ICICIBANK",
    "NSE_EQ|INE009A01021": "INFOSYS",
    "NSE_EQ|INE467B01029": "TCS",
}

# NIFTY Options - Dynamic ATM calculation
NIFTY_OPTIONS_PREFIX = "NSE_FO|NIFTY"
CURRENT_EXPIRY = "26FEB"  # Update weekly

# Strike step for NIFTY options
STRIKE_STEP = 50  # NIFTY options have 50-point steps

# ATM range configuration
ATM_STRIKES_ABOVE = 5   # Number of strikes above ATM
ATM_STRIKES_BELOW = 5   # Number of strikes below ATM

def get_atm_options(spot_price, expiry=CURRENT_EXPIRY):
    """
    Generate list of ATM +/-5 strike options based on spot price

    Args:
        spot_price: Current NIFTY spot price
        expiry: Option expiry string (e.g., '26FEB')

    Returns:
        dict with 'calls' and 'puts' lists
    """
    # Round to nearest strike
    atm_strike = round(spot_price / STRIKE_STEP) * STRIKE_STEP

    options = {
        'calls': [],
        'puts': []
    }

    # Generate strikes from ATM-5 to ATM+5
    for i in range(-ATM_STRIKES_BELOW, ATM_STRIKES_ABOVE + 1):
        strike = atm_strike + (i * STRIKE_STEP)

        call_symbol = f"{NIFTY_OPTIONS_PREFIX}{expiry}{strike}CE"
        put_symbol = f"{NIFTY_OPTIONS_PREFIX}{expiry}{strike}PE"

        options['calls'].append(call_symbol)
        options['puts'].append(put_symbol)

    return options

# All symbols combined (for initial subscription)
def get_all_symbols():
    """Get all symbols to subscribe"""
    symbols = [NIFTY_SPOT, NIFTY_FUTURES] + HEAVYWEIGHT_STOCKS
    return symbols


def get_stock_name(instrument_key):
    """Get readable stock name from instrument key"""
    return STOCK_NAMES.get(instrument_key, instrument_key.split('|')[1] if '|' in instrument_key else instrument_key)
