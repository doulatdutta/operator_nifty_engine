"""
Operator NIFTY Engine - Main Entry Point
"""

import logging
import time
from datetime import datetime
from config import settings, symbols
from feeds.upstox_ws import start_websocket, stop_websocket
from core.state_manager import get_state, update_state
from dashboard.verdict_engine import generate_verdict

# Setup logging
logging.basicConfig(
    level=settings.LOG_LEVEL,
    format=settings.LOG_FORMAT,
    handlers=[
        logging.FileHandler(settings.LOG_FILE),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)


def main():
    """Main application loop"""
    logger.info(f"Starting {settings.APP_NAME} v{settings.VERSION}")

    try:
        # Update system status
        update_state('system', {'status': 'STARTING'})

        # Get all symbols to subscribe
        all_symbols = symbols.get_all_symbols()
        logger.info(f"Subscribing to {len(all_symbols)} symbols")

        # Start WebSocket connection
        start_websocket(all_symbols)

        # Wait for connection
        time.sleep(3)

        update_state('system', {'status': 'RUNNING'})
        logger.info("System running - monitoring order flow...")

        # Main loop
        while True:
            try:
                # Generate verdict every few seconds
                verdict = generate_verdict()

                # Display current state (simple console output)
                state = get_state()

                print(f"\n{'='*60}")
                print(f"Time: {datetime.now().strftime('%H:%M:%S')}")
                print(f"NIFTY: {state['nifty']['ltp']:.2f}")
                print(f"Operator Bias: {state['operator_bias']['direction']} "
                      f"({state['operator_bias']['confidence']}%)")
                print(f"Signal: {verdict['action']}")
                if verdict['strike']:
                    print(f"Strike: {verdict['strike']}")
                print(f"{'='*60}")

                time.sleep(5)  # Update every 5 seconds

            except KeyboardInterrupt:
                logger.info("Shutdown requested")
                break
            except Exception as e:
                logger.error(f"Main loop error: {e}")
                time.sleep(1)

    except Exception as e:
        logger.error(f"Fatal error: {e}")

    finally:
        # Cleanup
        logger.info("Shutting down...")
        stop_websocket()
        update_state('system', {'status': 'STOPPED'})


if __name__ == "__main__":
    main()
