"""
Upstox REST API client for historical data and order placement
"""

import requests
import logging
from config import upstox_config

logger = logging.getLogger(__name__)


class UpstoxREST:
    """REST API client for Upstox"""

    def __init__(self):
        self.base_url = upstox_config.BASE_URL
        self.access_token = upstox_config.ACCESS_TOKEN
        self.headers = {
            "Authorization": f"Bearer {self.access_token}",
            "Accept": "application/json"
        }

    def get_historical_data(self, instrument_key, interval="1minute", from_date=None, to_date=None):
        """
        Fetch historical candle data

        Args:
            instrument_key: Instrument identifier
            interval: Candle interval (1minute, 5minute, 15minute, day)
            from_date: Start date (YYYY-MM-DD)
            to_date: End date (YYYY-MM-DD)

        Returns:
            list: Historical candles
        """
        try:
            endpoint = f"{self.base_url}/historical-candle/{instrument_key}/{interval}/{to_date}/{from_date}"

            response = requests.get(endpoint, headers=self.headers)
            response.raise_for_status()

            data = response.json()
            return data.get('data', {}).get('candles', [])

        except Exception as e:
            logger.error(f"Historical data fetch error: {e}")
            return []

    def get_market_quote(self, instrument_key):
        """
        Get current market quote

        Args:
            instrument_key: Instrument identifier

        Returns:
            dict: Market quote data
        """
        try:
            endpoint = f"{self.base_url}/market-quote/quotes"
            params = {"instrument_key": instrument_key}

            response = requests.get(endpoint, headers=self.headers, params=params)
            response.raise_for_status()

            return response.json().get('data', {})

        except Exception as e:
            logger.error(f"Market quote fetch error: {e}")
            return {}

    def get_option_chain(self, instrument_key, expiry):
        """
        Get option chain data

        Args:
            instrument_key: Underlying instrument
            expiry: Expiry date

        Returns:
            dict: Option chain data
        """
        try:
            endpoint = f"{self.base_url}/option/chain"
            params = {
                "instrument_key": instrument_key,
                "expiry_date": expiry
            }

            response = requests.get(endpoint, headers=self.headers, params=params)
            response.raise_for_status()

            return response.json().get('data', [])

        except Exception as e:
            logger.error(f"Option chain fetch error: {e}")
            return {}

    def place_order(self, order_params):
        """
        Place order (BUY/SELL)

        Args:
            order_params: dict with order details
                {
                    'instrument_key': 'NSE_FO|NIFTY24FEB23500CE',
                    'quantity': 50,
                    'transaction_type': 'BUY',
                    'order_type': 'MARKET',
                    'product': 'D',  # I=Intraday, D=Delivery
                    'validity': 'DAY'
                }

        Returns:
            dict: Order response
        """
        try:
            endpoint = f"{self.base_url}/order/place"

            response = requests.post(endpoint, headers=self.headers, json=order_params)
            response.raise_for_status()

            logger.info(f"Order placed: {response.json()}")
            return response.json()

        except Exception as e:
            logger.error(f"Order placement error: {e}")
            return {"status": "error", "message": str(e)}

    def get_positions(self):
        """
        Get current positions

        Returns:
            list: Current positions
        """
        try:
            endpoint = f"{self.base_url}/portfolio/short-term-positions"

            response = requests.get(endpoint, headers=self.headers)
            response.raise_for_status()

            return response.json().get('data', [])

        except Exception as e:
            logger.error(f"Positions fetch error: {e}")
            return []


# Module-level instance
rest_client = UpstoxREST()
