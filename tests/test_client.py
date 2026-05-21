import unittest
from unittest.mock import patch, MagicMock
import hmac
import hashlib
import requests

from bot.client import (
    BinanceFuturesClient,
    BinanceClientError,
    BinanceNetworkError,
    BinanceAPIError
)

class TestBinanceFuturesClient(unittest.TestCase):

    def setUp(self):
        self.api_key = "test_api_key"
        self.api_secret = "test_api_secret"

    def test_client_init_mock(self):
        # Client initialized with mock=True should be in mock mode
        client = BinanceFuturesClient(mock=True)
        self.assertTrue(client.mock)

        # Client initialized without keys should fallback to mock mode
        client_no_keys = BinanceFuturesClient()
        self.assertTrue(client_no_keys.mock)

    @patch('requests.get')
    def test_sync_time(self, mock_get):
        # Mock time response
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"serverTime": 1600000000000}
        mock_get.return_value = mock_response

        client = BinanceFuturesClient(api_key=self.api_key, api_secret=self.api_secret, mock=False)
        
        # Verify sync_time was called and set time_offset
        self.assertFalse(client.mock)
        mock_get.assert_called_with("https://testnet.binancefuture.com/fapi/v1/time", timeout=10)
        self.assertIsNotNone(client.time_offset)

    def test_signature_generation(self):
        # Instantiate client with mock=True to skip sync_time in constructor
        client = BinanceFuturesClient(api_key=self.api_key, api_secret=self.api_secret, mock=True)
        
        query_string = "symbol=BTCUSDT&side=BUY&type=LIMIT&quantity=1&price=30000&timeInForce=GTC&timestamp=1600000000000"
        
        # Manually compute expected signature
        expected_sig = hmac.new(
            self.api_secret.encode('utf-8'),
            query_string.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()
        
        # Call client signature generation method
        client_sig = client._sign_payload(query_string)
        self.assertEqual(client_sig, expected_sig)

    def test_simulate_mock_order(self):
        client = BinanceFuturesClient(mock=True)
        
        # Test Market Mock Order
        market_res = client.place_order(symbol="BTCUSDT", side="BUY", order_type="MARKET", quantity=0.5)
        self.assertEqual(market_res["symbol"], "BTCUSDT")
        self.assertEqual(market_res["side"], "BUY")
        self.assertEqual(market_res["type"], "MARKET")
        self.assertEqual(market_res["status"], "FILLED")
        self.assertEqual(float(market_res["executedQty"]), 0.5)
        self.assertGreater(float(market_res["avgPrice"]), 0)

        # Test Limit Mock Order
        limit_res = client.place_order(symbol="ETHUSDT", side="SELL", order_type="LIMIT", quantity=2.0, price=3000.0)
        self.assertEqual(limit_res["symbol"], "ETHUSDT")
        self.assertEqual(limit_res["side"], "SELL")
        self.assertEqual(limit_res["type"], "LIMIT")
        self.assertEqual(limit_res["status"], "NEW")
        self.assertEqual(float(limit_res["origQty"]), 2.0)
        self.assertEqual(float(limit_res["price"]), 3000.0)
        self.assertEqual(float(limit_res["executedQty"]), 0.0)

    @patch('requests.request')
    def test_request_success(self, mock_request):
        # Setup mock response
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"orderId": 987654, "status": "NEW"}
        mock_response.text = '{"orderId": 987654, "status": "NEW"}'
        mock_request.return_value = mock_response

        # Skip sync_time in constructor by setting client.mock = False post-init
        client = BinanceFuturesClient(api_key=self.api_key, api_secret=self.api_secret, mock=True)
        client.mock = False  # Enable real request execution
        
        res = client._request("POST", "/fapi/v1/order", params={"symbol": "BTCUSDT"}, signed=False)
        self.assertEqual(res["orderId"], 987654)
        self.assertEqual(res["status"], "NEW")

    @patch('requests.request')
    def test_request_api_error(self, mock_request):
        # Setup mock response returning a Binance error code
        mock_response = MagicMock()
        mock_response.status_code = 400
        mock_response.json.return_value = {"code": -2019, "msg": "Margin is insufficient."}
        mock_response.text = '{"code": -2019, "msg": "Margin is insufficient."}'
        mock_request.return_value = mock_response

        client = BinanceFuturesClient(api_key=self.api_key, api_secret=self.api_secret, mock=True)
        client.mock = False
        
        with self.assertRaises(BinanceAPIError) as ctx:
            client._request("POST", "/fapi/v1/order", params={"symbol": "BTCUSDT"}, signed=False)
        
        self.assertEqual(ctx.exception.code, -2019)
        self.assertIn("Margin is insufficient", ctx.exception.message)

    @patch('requests.request')
    def test_request_network_error(self, mock_request):
        # Setup request throwing connection error
        mock_request.side_effect = requests.ConnectionError("Connection timed out")

        client = BinanceFuturesClient(api_key=self.api_key, api_secret=self.api_secret, mock=True)
        client.mock = False
        
        with self.assertRaises(BinanceNetworkError):
            client._request("POST", "/fapi/v1/order", params={"symbol": "BTCUSDT"}, signed=False)


if __name__ == "__main__":
    unittest.main()
