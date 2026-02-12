
import upstox_client.feeder
import inspect

print("upstox_client.feeder dir:", dir(upstox_client.feeder))

# Check for submodules
for name, obj in inspect.getmembers(upstox_client.feeder):
    print(f"Member: {name}")

try:
    from upstox_client.feeder import market_data_feed
    print("Imported market_data_feed")
except ImportError as e:
    print(f"Custom Import Error: {e}")
