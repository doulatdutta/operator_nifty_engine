"""
Trading symbols and instruments
"""

# NIFTY Spot and Futures
NIFTY_SPOT = "NSE_INDEX|Nifty 50"
NIFTY_FUTURES = "NSE_FO|NIFTY24FEB"  # Update expiry as needed

# Heavyweight stocks (Top contributors to NIFTY)
HEAVYWEIGHT_STOCKS = [
    "NSE_EQ|RELIANCE",
    "NSE_EQ|HDFCBANK",
    "NSE_EQ|ICICIBANK",
    "NSE_EQ|INFY",
    "NSE_EQ|TCS"
]

# NIFTY Options - Dynamic ATM calculation
# These will be calculated dynamically based on NIFTY spot price
# Format: NSE_FO|NIFTY24FEB23500CE
NIFTY_OPTIONS_PREFIX = "NSE_FO|NIFTY"
CURRENT_EXPIRY = "24FEB"  # Update weekly

# Strike step for NIFTY options
STRIKE_STEP = 50  # NIFTY options have 50-point steps

# ATM range configuration
ATM_STRIKES_ABOVE = 10  # Number of strikes above ATM
ATM_STRIKES_BELOW = 10  # Number of strikes below ATM

def get_atm_options(spot_price, expiry=CURRENT_EXPIRY):
    """
    Generate list of ATM ±10 strike options based on spot price

    Args:
        spot_price: Current NIFTY spot price
        expiry: Option expiry string (e.g., '24FEB')

    Returns:
        dict with 'calls' and 'puts' lists
    """
    # Round to nearest strike
    atm_strike = round(spot_price / STRIKE_STEP) * STRIKE_STEP

    options = {
        'calls': [],
        'puts': []
    }

    # Generate strikes from ATM-10 to ATM+10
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
