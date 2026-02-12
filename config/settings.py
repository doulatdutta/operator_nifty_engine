"""
General application settings
"""

# Application metadata
APP_NAME = "Operator NIFTY Engine"
VERSION = "1.0.0"
AUTHOR = "Your Name"

# Market timings (IST)
MARKET_OPEN = "09:15"
MARKET_CLOSE = "15:30"
TRADING_START = "09:30"  # Avoid first 15 minutes
TRADING_END = "15:15"    # Avoid last 15 minutes

# Logging configuration
LOG_LEVEL = "INFO"  # DEBUG, INFO, WARNING, ERROR
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
LOG_FILE = "logs/operator_engine.log"

# Storage paths
DATA_DIR = "data/"
TICK_DATA_DIR = "data/ticks/"
TRADE_DATA_DIR = "data/trades/"
SESSION_DATA_DIR = "data/sessions/"

# Performance settings
TICK_BUFFER_SIZE = 1000  # Number of ticks to buffer before processing
CANDLE_UPDATE_INTERVAL = 1  # seconds

# Dashboard settings
DASHBOARD_UPDATE_INTERVAL = 2  # seconds
ENABLE_WEB_DASHBOARD = True
DASHBOARD_PORT = 5000
