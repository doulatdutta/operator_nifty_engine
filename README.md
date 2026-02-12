# Operator NIFTY Engine

**Real-time Market Operator Footprint Detection System for Indian Options Trading**

## 🎯 Project Goal

Detect institutional/operator positioning in NIFTY 50 by analyzing:
- Top 3-5 heavyweight stock order flow (RELIANCE, HDFCBANK, ICICIBANK, INFY, TCS)
- ATM ±10 strikes options order flow (calls vs puts)
- NIFTY spot price behavior and confirmation candles

The system provides actionable trading signals: **BUY CE / BUY PE / NO TRADE**

---

## 🏗️ Architecture Overview

```
Data Flow: Upstox WebSocket → Tick Processor → Order Flow Analysis → 
           Operator Intent Detection → Confirmation Gate → Dashboard Verdict
```

### Key Components

1. **Feeds Layer** - Upstox WebSocket integration for real-time tick data
2. **Order Flow Layer** - Stock, option, and futures flow analysis
3. **Analysis Layer** - Operator intent scoring and bias detection
4. **Confirmation Layer** - Structure and volume confirmation before entry
5. **Dashboard Layer** - Human-readable verdict engine
6. **Execution Layer** - Paper/live trading automation (future)

---

## 📁 Project Structure

```
operator_nifty_engine/
│
├── config/               # Configuration files
│   ├── settings.py       # General settings
│   ├── upstox_config.py  # API credentials
│   ├── symbols.py        # Trading symbols
│   └── thresholds.py     # Detection thresholds
│
├── feeds/                # Data ingestion
│   ├── upstox_ws.py      # WebSocket client
│   ├── upstox_rest.py    # REST API client
│   └── feed_router.py    # Tick routing logic
│
├── core/                 # Core processing
│   ├── tick_processor.py # Tick normalization
│   ├── candle_builder.py # OHLCV construction
│   └── state_manager.py  # Global state management
│
├── orderflow/            # Order flow analysis
│   ├── stock_flow.py     # Heavyweight stock flow
│   ├── option_flow.py    # ATM options flow
│   └── futures_flow.py   # NIFTY futures flow
│
├── analysis/             # Intelligence layer
│   ├── heavyweight_engine.py    # Stock correlation
│   ├── option_pressure_engine.py # Call/put pressure
│   ├── nifty_context.py         # Market regime
│   ├── operator_intent.py       # Bias scoring
│   └── expiry_detector.py       # Weekly expiry logic
│
├── confirmation/         # Entry validation
│   ├── structure_confirm.py # Price structure
│   ├── volume_confirm.py    # Volume confirmation
│   └── entry_gate.py        # Final entry decision
│
├── dashboard/            # User interface
│   ├── app.py            # Dashboard application
│   ├── home_state.py     # Dashboard state
│   ├── snapshot_builder.py # Market snapshot
│   ├── verdict_engine.py # Final verdict
│   └── templates/        # HTML templates
│
├── execution/            # Trade execution
│   ├── paper_engine.py       # Simulated trading
│   ├── live_engine.py        # Live order placement
│   └── position_manager.py   # Position tracking
│
├── storage/              # Data persistence
│   ├── tick_store.py     # Tick storage
│   ├── trade_store.py    # Trade history
│   └── session_store.py  # Session logs
│
├── logs/                 # Log files (gitignored)
├── data/                 # Market data cache (gitignored)
│
├── main.py               # Application entry point
├── requirements.txt      # Python dependencies
└── README.md            # This file
```

---

## 🚀 Quick Start

### 1. Installation

```bash
# Clone repository
cd operator_nifty_engine

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Configuration

Edit `config/upstox_config.py`:

```python
API_KEY = "your_api_key"
API_SECRET = "your_api_secret"
ACCESS_TOKEN = "your_access_token"  # Generate from Upstox dashboard
```

Edit `config/symbols.py` to customize stocks and options to track.

### 3. Run the System

```bash
# Activate virtual environment (Windows)
.\venv\Scripts\Activate.ps1

# Start the main engine
.\venv\Scripts\python.exe main.py

# Access dashboard at:
# http://localhost:5000
```

### 4. Troubleshooting: Force Stop Python Processes

If the application doesn't stop properly with `Ctrl+C`, use these commands:

**Method 1: Kill All Python Processes**
```powershell
taskkill /F /IM python.exe
```
- `/F` = Force kill
- `/IM` = Image name (process name)
- Kills **ALL** python.exe processes at once

**Method 2: Kill Specific Process by PID**
```powershell
taskkill /F /PID <process_id>
```
Use this when you know the specific Process ID

**Method 3: PowerShell - Kill All Python**
```powershell
Get-Process python | Stop-Process -Force
```

**Method 4: Force Kill All Python (Recommended)**
```powershell
Get-Process | Where-Object {$_.ProcessName -eq "python"} | ForEach-Object { Stop-Process -Id $_.Id -Force }
```

After killing processes, restart the application:
```powershell
.\venv\Scripts\python.exe main.py
```

The dashboard will be accessible at **http://localhost:5000**


---

## 🧠 How It Works

### Step 1: Data Collection
- Connects to Upstox WebSocket for real-time tick data
- Subscribes to heavyweight stocks, NIFTY spot, NIFTY futures, and ATM ±10 options

### Step 2: Order Flow Analysis
- **Stock Flow**: Detects aggressive buying/selling in top stocks
- **Option Flow**: Tracks ATM call/put volume, OI changes, premium spikes
- **Futures Flow**: Monitors NIFTY futures positioning

### Step 3: Operator Intent Detection
Combines all signals to generate operator bias:
- **BULLISH**: Operator building long positions
- **BEARISH**: Operator building short positions
- **NEUTRAL**: No clear positioning

Confidence score: 0-100%

### Step 4: Confirmation Gate
Waits for price structure and volume confirmation:
- Higher high/lower low in direction of bias
- Volume expansion on confirmation candle
- No conflicting signals from other timeframes

### Step 5: Dashboard Verdict

**Example Output:**
```
Market Context: Trend Day (Bullish)
Operator Bias: Strong Long (82%)

Heavyweights:
✓ RELIANCE aggressive buying
✓ HDFCBANK absorption at support
✓ ICICIBANK breakout with volume

Options:
✓ ATM calls aggressive buying (23500 CE spike)
✓ Put OI unwinding (-15%)

VERDICT:
👉 BUY NIFTY 23500 CE
   Entry: ₹180
   SL: 23420 (structure break)
   Exit: Structure reversal or 3:20 PM
   Confidence: 82%
```

### Step 6: Execution (Future)
- Paper trading: Simulates trades and tracks P&L
- Live trading: Auto-places orders via Upstox API

---

## 📊 Key Metrics Tracked

### Stock Order Flow
- Buy/sell delta (large lot bias)
- Absorption patterns (hidden liquidity)
- Aggression score (market order intensity)

### Options Flow
- ATM call volume vs put volume
- OI change (buildup vs unwinding)
- Premium change rate (demand indicator)

### Confirmation Signals
- Structure: Higher highs (bullish) / Lower lows (bearish)
- Volume: 1.5x average on confirmation candle
- Time: No whipsaw within last 3 candles

---

## ⚙️ Configuration Parameters

### Thresholds (config/thresholds.py)

```python
# Stock flow thresholds
AGGRESSIVE_VOLUME_MULTIPLIER = 2.0  # 2x average = aggressive
ABSORPTION_THRESHOLD = 0.7          # 70% volume absorbed

# Option flow thresholds
ATM_STRIKES_RANGE = 10              # ±10 strikes from ATM
VOLUME_SPIKE_MULTIPLIER = 3.0       # 3x average = spike
OI_CHANGE_THRESHOLD = 10.0          # 10% OI change = significant

# Confirmation thresholds
MIN_CONFIDENCE = 70                 # Minimum 70% confidence to trade
VOLUME_CONFIRMATION = 1.5           # 1.5x volume on confirmation
```

Adjust these based on your backtesting results.

---

## 🎯 Trading Rules

### Entry Conditions (ALL must be true)
1. Operator bias ≥ 70% confidence
2. Heavyweight stocks showing coordinated flow
3. ATM options pressure aligned with bias
4. Confirmation candle with structure + volume
5. Current time between 9:30 AM - 3:15 PM

### Exit Conditions (ANY triggers exit)
1. Structure break (reversal candle)
2. Volume drops below threshold
3. Time = 3:20 PM (avoid late-day risk)
4. Stop-loss hit (configurable, e.g., 1.5% from entry)

### No Trade Conditions
- Choppy market (no clear bias)
- Conflicting signals across assets
- Low confidence (<70%)
- Near market open (9:15-9:30) or close (3:15-3:30)

---

## 📈 Expected Performance

### Realistic Expectations
- **Win Rate**: 55-65% (order flow is probabilistic, not deterministic)
- **Risk-Reward**: 1:1.5 to 1:2 (confirmation wait reduces R:R but improves quality)
- **Daily Signals**: 2-5 trades per day (high selectivity)
- **Best Market Conditions**: Trending days with clear heavyweight moves

### What This System Does Well
- Detects sustained institutional positioning
- Avoids false breakouts via confirmation wait
- Provides clear, actionable dashboard output

### What This System Struggles With
- Very fast scalp moves (<1 min)
- Extremely choppy range-bound days
- Gap openings with overnight news

---

## 🔧 Development Roadmap

### Phase 1: Core Engine (Current)
- [x] Project structure
- [x] Upstox WebSocket integration
- [x] Tick processor and candle builder
- [x] Global state manager

### Phase 2: Order Flow Analysis
- [ ] Stock flow module
- [ ] Option flow module
- [ ] Futures flow module

### Phase 3: Intelligence Layer
- [ ] Operator intent scoring
- [ ] Confirmation logic
- [x] Dashboard verdict engine

### Phase 4: Execution & Testing
- [ ] Paper trading engine
- [ ] Backtesting framework
- [ ] Live trading integration

### Phase 5: Optimization
- [ ] Machine learning for threshold tuning
- [ ] Multi-timeframe analysis
- [ ] Alert system (Telegram/Email)

---

## 🛠️ Dependencies

See `requirements.txt` for full list. Key libraries:
- `upstox-python-sdk` - Upstox API integration
- `websocket-client` - WebSocket connections
- `pandas` - Data manipulation
- `numpy` - Numerical computations
- `streamlit` - Dashboard (optional)

---

## ⚠️ Disclaimer

This system is for **educational and research purposes only**. 

- **Not financial advice**: Algorithmic trading involves substantial risk
- **Past performance ≠ future results**: Market conditions change
- **Paper trade first**: Test thoroughly before live trading
- **Capital at risk**: Only trade with money you can afford to lose

Always comply with SEBI regulations and exchange guidelines.

---

## 📧 Support

For questions or contributions, please open an issue in the repository.

**Built with focus. Trade with discipline.**

---

## 📜 License

MIT License - Feel free to modify and use for your trading research.
