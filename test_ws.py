
import logging
import time
from config import upstox_config
from feeds.upstox_ws import UpstoxWebSocket

# Configure logging
logging.basicConfig(level=logging.DEBUG)

def main():
    print("Starting isolated WS test...")
    
    # Subscribe only to Reliance
    symbols = ["NSE_EQ|RELIANCE"]
    
    ws = UpstoxWebSocket(symbols)
    ws.connect()
    
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        ws.disconnect()

if __name__ == "__main__":
    main()
