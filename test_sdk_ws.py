"""
Minimal SDK test: connect to Upstox V3 WebSocket and print all messages.
"""
import upstox_client
from upstox_client.feeder import MarketDataStreamerV3
import time

from config import upstox_config

# Setup SDK client
configuration = upstox_client.Configuration()
configuration.access_token = upstox_config.ACCESS_TOKEN
api_client = upstox_client.ApiClient(configuration)

# Subscribe to just NIFTY spot
symbols = ["NSE_INDEX|Nifty 50"]
mode = "ltpc"

streamer = MarketDataStreamerV3(
    api_client=api_client,
    instrumentKeys=symbols,
    mode=mode
)

msg_count = 0

def on_open():
    print("[OPEN] WebSocket connected")

def on_message(data):
    global msg_count
    msg_count += 1
    msg_type = data.get("type", "unknown")
    print(f"\n[MSG #{msg_count}] type={msg_type}")
    
    if msg_type == "live_feed":
        feeds = data.get("feeds", {})
        for key, val in feeds.items():
            print(f"  Instrument: {key}")
            # Try to extract LTP
            ltpc = val.get("ltpc", {})
            ff = val.get("ff", {})
            if ltpc:
                print(f"  LTP (ltpc): {ltpc.get('ltp')}")
            if ff:
                idx = ff.get("indexFF", {})
                mkt = ff.get("marketFF", {})
                if idx:
                    print(f"  LTP (indexFF): {idx.get('ltpc', {}).get('ltp')}")
                if mkt:
                    print(f"  LTP (marketFF): {mkt.get('ltpc', {}).get('ltp')}")
    elif msg_type == "market_info":
        print(f"  Market segments: {list(data.get('marketInfo', {}).get('segmentStatus', {}).keys())}")
    else:
        # Print first 200 chars of unknown types
        print(f"  Raw: {str(data)[:200]}")

def on_error(error):
    print(f"[ERROR] {error}")

def on_close(*args):
    print(f"[CLOSE] {args}")

streamer.on("open", on_open)
streamer.on("message", on_message)
streamer.on("error", on_error)
streamer.on("close", on_close)

print(f"Connecting to Upstox V3 WebSocket...")
print(f"Symbols: {symbols}")
print(f"Mode: {mode}")
print(f"Token (first 20 chars): {upstox_config.ACCESS_TOKEN[:20]}...")

streamer.connect()

try:
    # Wait up to 30 seconds for data
    for i in range(30):
        time.sleep(1)
        if i % 5 == 0:
            print(f"  ... waiting ({i}s, {msg_count} messages received)")
except KeyboardInterrupt:
    pass

print(f"\nDone. Total messages received: {msg_count}")
streamer.disconnect()
