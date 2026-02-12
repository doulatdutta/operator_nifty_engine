
import upstox_client.feeder.proto.MarketDataFeedV3_pb2 as pb
import inspect

print("Protobuf module loaded:", pb)
print("Members:", dir(pb))

for name, obj in inspect.getmembers(pb):
    if not name.startswith("_"):
        print(f"Member: {name}")

try:
    feed_response = pb.FeedResponse()
    print("FeedResponse instantiated successfully")
except Exception as e:
    print(f"Error instantiating FeedResponse: {e}")
