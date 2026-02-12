"""
Detection thresholds for order flow and operator intent
Tune these based on backtesting and market conditions
"""

# ============================================
# STOCK ORDER FLOW THRESHOLDS
# ============================================

# Volume-based thresholds
AGGRESSIVE_VOLUME_MULTIPLIER = 2.0  # 2x average volume = aggressive
NORMAL_VOLUME_RANGE = (0.7, 1.3)    # 70%-130% of average = normal

# Absorption detection
ABSORPTION_THRESHOLD = 0.70  # 70% of volume absorbed without price move
ABSORPTION_PRICE_TOLERANCE = 0.002  # 0.2% price move = no absorption

# Large lot trader (LLT) detection
LARGE_LOT_THRESHOLD = 5000  # Trades above 5000 shares = LLT
LLT_AGGRESSION_SCORE = 75   # Score above 75 = aggressive LLT

# ============================================
# OPTIONS ORDER FLOW THRESHOLDS
# ============================================

# Volume spike detection
VOLUME_SPIKE_MULTIPLIER = 3.0  # 3x average = significant spike
VOLUME_SPIKE_DURATION = 5      # Sustained for 5 minutes

# Open Interest changes
OI_CHANGE_THRESHOLD = 10.0  # 10% OI change = significant
OI_BUILD_THRESHOLD = 15.0   # 15% OI increase = strong build
OI_UNWIND_THRESHOLD = -10.0 # -10% OI decrease = unwinding

# Premium change rate
PREMIUM_SPIKE_PERCENT = 5.0  # 5% premium increase in 1 minute
PREMIUM_DECAY_PERCENT = -3.0 # -3% premium decrease in 1 minute

# Call/Put ratio thresholds
PCR_BULLISH = 0.7   # Put-Call Ratio below 0.7 = bullish
PCR_BEARISH = 1.3   # Put-Call Ratio above 1.3 = bearish
PCR_NEUTRAL = (0.8, 1.2)  # Between 0.8-1.2 = neutral

# ============================================
# OPERATOR INTENT SCORING
# ============================================

# Confidence scoring weights
WEIGHT_STOCK_FLOW = 0.40      # 40% weight to stock flow
WEIGHT_OPTION_FLOW = 0.35     # 35% weight to option flow
WEIGHT_FUTURES_FLOW = 0.25    # 25% weight to futures flow

# Minimum confidence to generate signal
MIN_CONFIDENCE_FOR_SIGNAL = 70  # 70% confidence required

# Bias classification thresholds
STRONG_BULLISH = 80  # Above 80 = strong bullish
BULLISH = 60         # 60-80 = bullish
NEUTRAL = (40, 60)   # 40-60 = neutral
BEARISH = 40         # Below 40 = bearish
STRONG_BEARISH = 20  # Below 20 = strong bearish

# ============================================
# CONFIRMATION THRESHOLDS
# ============================================

# Volume confirmation
VOLUME_CONFIRMATION_MULTIPLIER = 1.5  # 1.5x volume on confirmation candle
MIN_VOLUME_FOR_CONFIRMATION = 100000  # Minimum absolute volume

# Structure confirmation
STRUCTURE_LOOKBACK_CANDLES = 3  # Look back 3 candles for structure
BREAKOUT_THRESHOLD = 0.003      # 0.3% move to confirm breakout

# Time-based filters
MIN_TIME_BETWEEN_SIGNALS = 15   # 15 minutes between signals
AVOID_FIRST_MINUTES = 15        # Skip first 15 minutes of market
AVOID_LAST_MINUTES = 15         # Skip last 15 minutes of market

# Whipsaw protection
MAX_REVERSALS_IN_PERIOD = 2     # Max 2 reversals in 15 minutes
REVERSAL_COOLDOWN = 10          # 10 minutes cooldown after reversal

# ============================================
# RISK MANAGEMENT
# ============================================

# Stop-loss settings
DEFAULT_SL_PERCENT = 1.5        # 1.5% stop-loss from entry
STRUCTURE_SL_BUFFER = 0.002     # 0.2% buffer below/above structure

# Position sizing
MAX_POSITION_SIZE = 50          # Maximum lots per trade
RISK_PER_TRADE_PERCENT = 2.0    # Risk 2% of capital per trade

# Time-based exits
MAX_TRADE_DURATION = 120        # 120 minutes max trade duration
EXIT_BEFORE_CLOSE = 10          # Exit 10 minutes before market close

# ============================================
# DEBUGGING & CALIBRATION
# ============================================

# Enable detailed logging for specific modules
DEBUG_STOCK_FLOW = False
DEBUG_OPTION_FLOW = False
DEBUG_OPERATOR_INTENT = True
DEBUG_CONFIRMATION = True

# Dry run mode (no actual trades)
DRY_RUN_MODE = True
