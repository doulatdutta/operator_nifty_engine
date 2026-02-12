
import upstox_client
import inspect
import sys

print(f"Python version: {sys.version}")
print(f"upstox_client file: {upstox_client.__file__}")

# List all attributes of upstox_client
for name, obj in inspect.getmembers(upstox_client):
    if not name.startswith("_"):
        print(f"Member: {name}")

# Try to find MarketDataFeed
try:
    from upstox_client.feeder.market_data_feed import MarketDataFeed
    print("Found MarketDataFeed via import")
    print("MarketDataFeed members:", dir(MarketDataFeed))
except ImportError as e:
    print(f"ImportError: {e}")

# Try via upstox_client directly
if hasattr(upstox_client, 'MarketDataFeed'):
    print("Found MarketDataFeed in upstox_client")
