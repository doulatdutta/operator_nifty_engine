
import upstox_client
import inspect

print("upstox_client dir:", dir(upstox_client))

try:
    from upstox_client.feeder import market_data_feed
    print("market_data_feed dir:", dir(market_data_feed))
except ImportError:
    print("Could not import market_data_feed")

try:
    import google.protobuf.json_format as json_format
    print("json_format imported")
except ImportError:
    print("json_format not found")
