"""
Quick test: subscribe to stocks and options in ltpc mode
"""
import upstox_client
from upstox_client.feeder import MarketDataStreamerV3
import time

from config import upstox_config

configuration = upstox_client.Configuration()
configuration.access_token = upstox_config.ACCESS_TOKEN
api_client = upstox_client.ApiClient(configuration)

# Test various symbol formats
symbols = [
    "NSE_INDEX|Nifty 50",
    "NSE_EQ|RELIANCE",
    "NSE_EQ|INE002A01018",  # RELIANCE ISIN
    "NSE_FO|NIFTY26FEBFUT",
]

streamer = MarketDataStreamerV3(
    api_client=api_client,
    instrumentKeys=symbols,
    mode="ltpc"
)

count = 0
seen = set()

def on_open():
    print("[OPEN] Connected")

def on_message(data):
    global count
    count += 1
    msg_type = data.get("type", "")
    if msg_type == "live_feed":
        feeds = data.get("feeds", {})
        for k, v in feeds.items():
            if k not in seen:
                seen.add(k)
                print(f"\n  [NEW INSTRUMENT] {k}")
                print(f"    Data keys: {list(v.keys())}")
                # Try to extract LTP
                ltpc = v.get("ltpc", {})
                ff = v.get("ff", {})
                if ltpc:
                    print(f"    LTP: {ltpc.get('ltp')}")
                if ff:
                    print(f"    FF keys: {list(ff.keys())}")
    elif msg_type == "market_info":
        print(f"[INFO] Market segments active")
    
    if count % 20 == 0:
        print(f"  ... {count} msgs, {len(seen)} unique instruments: {seen}")

def on_error(e):
    print(f"[ERROR] {e}")

streamer.on("open", on_open)
streamer.on("message", on_message)
streamer.on("error", on_error)

print(f"Testing symbols: {symbols}")
streamer.connect()

try:
    for i in range(20):
        time.sleep(1)
        if i % 5 == 0:
            print(f"  ... {i}s, {count} msgs, instruments seen: {seen}")
except KeyboardInterrupt:
    pass

print(f"\nDone. {count} messages, instruments: {seen}")
streamer.disconnect()
