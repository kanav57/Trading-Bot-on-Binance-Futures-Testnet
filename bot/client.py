import time
import hmac
import hashlib
import logging
from urllib.parse import urlencode
import requests

logger = logging.getLogger("trading_bot.client")

class BinanceError(Exception):
    """Base exception for Binance Trading Bot"""
    pass

class BinanceClientError(BinanceError):
    """Raised for client-side configuration or validation errors"""
    pass

class BinanceNetworkError(BinanceError):
    """Raised for network connectivity issues"""
    pass

class BinanceAPIError(BinanceError):
    """Raised when Binance API returns an error response (HTTP 4xx/5xx)"""
    def __init__(self, code: int, message: str, status_code: int = None):
        self.code = code
        self.message = message
        self.status_code = status_code
        super().__init__(f"Binance API Error Code {code}: {message} (HTTP {status_code})")


class BinanceFuturesClient:
    """
    Binance USDT-M Futures Testnet API Client.
    Handles signing, request transmission, time synchronization, and errors.
    """
    def __init__(self, api_key: str = None, api_secret: str = None, base_url: str = "https://testnet.binancefuture.com", mock: bool = False):
        self.api_key = api_key
        self.api_secret = api_secret
        self.base_url = base_url.rstrip("/")
        self.mock = mock
        self.time_offset = 0

        if not self.mock:
            if not self.api_key or not self.api_secret:
                logger.warning("API credentials missing. Falling back to mock mode.")
                self.mock = True
            else:
                logger.info("Initializing live Binance Futures Testnet client.")
                try:
                    self.sync_time()
                except Exception as e:
                    logger.warning("Failed to sync server time (%s). Using local time offset.", str(e))
        else:
            logger.info("Initializing MOCK Binance Futures Testnet client.")

    def sync_time(self):
        """
        Synchronizes local system clock with Binance server clock to prevent timestamp errors (-1021).
        """
        url = f"{self.base_url}/fapi/v1/time"
        logger.debug("Syncing time with Binance: GET %s", url)
        try:
            local_before = int(time.time() * 1000)
            res = requests.get(url, timeout=10)
            local_after = int(time.time() * 1000)
            
            res.raise_for_status()
            server_time = res.json()["serverTime"]
            
            # Simple round-trip time approximation for clock offset
            rtt = (local_after - local_before) // 2
            self.time_offset = server_time - (local_before + rtt)
            logger.info("Time synced. Local-to-server offset: %d ms (RTT: %d ms)", self.time_offset, rtt)
        except requests.RequestException as e:
            logger.error("Error syncing server time: %s", str(e))
            raise BinanceNetworkError(f"Failed to fetch server time: {e}") from e

    def _get_timestamp(self) -> int:
        """Returns the synchronized current timestamp in milliseconds."""
        return int(time.time() * 1000) + self.time_offset

    def _sign_payload(self, query_string: str) -> str:
        """Generates SHA256 HMAC signature of the query string using API secret."""
        if not self.api_secret:
            raise BinanceClientError("API Secret is required for signing requests.")
        return hmac.new(
            self.api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256
        ).hexdigest()

    def _request(self, method: str, endpoint: str, params: dict = None, signed: bool = False) -> dict:
        """
        Internal request helper to execute HTTP requests with signing, logging, and error handling.
        """
        if self.mock:
            # Mock mode implementation is handled directly by high level functions or a simulator helper.
            raise BinanceClientError("Internal request helper called during Mock Mode.")

        url = f"{self.base_url}{endpoint}"
        params = params.copy() if params else {}

        # Handle signing parameters
        if signed:
            params["timestamp"] = self._get_timestamp()
            query_string = urlencode(params)
            params["signature"] = self._sign_payload(query_string)

        headers = {
            "Content-Type": "application/json",
            "X-MBX-APIKEY": self.api_key
        }

        logger.debug("API Request: %s %s | Params: %s", method, endpoint, {k: (v if k != 'signature' else '***') for k, v in params.items()})

        try:
            response = requests.request(method, url, params=params, headers=headers, timeout=15)
            logger.debug("API Response Status Code: %d", response.status_code)
            
            # Log full response payload in debug level
            logger.debug("API Response Body: %s", response.text)
            
            # Check for API-specific error code payloads (status code != 200)
            if response.status_code != 200:
                try:
                    err_json = response.json()
                    code = err_json.get("code", -1)
                    msg = err_json.get("msg", "Unknown Binance API error")
                    logger.error("Binance API returned error %d: %s", code, msg)
                    raise BinanceAPIError(code, msg, response.status_code)
                except ValueError as e:
                    # In case response body isn't JSON
                    logger.error("Failed to parse error JSON. Status: %d, Response: %s", response.status_code, response.text)
                    raise BinanceAPIError(-1, f"HTTP Error {response.status_code}: {response.text}", response.status_code) from e

            return response.json()

        except requests.Timeout as e:
            logger.error("Network request timed out: %s %s", method, endpoint)
            raise BinanceNetworkError(f"Request to {endpoint} timed out: {e}") from e
        except requests.RequestException as e:
            logger.error("Network request failed: %s", str(e))
            raise BinanceNetworkError(f"Network error executing request: {e}") from e

    def place_order(self, symbol: str, side: str, order_type: str, quantity: float, price: float = None, stop_price: float = None) -> dict:
        """
        Places a USDT-M Futures Order.
        Supports MARKET, LIMIT, and STOP_LIMIT.
        """
        # If mock mode, return a simulated Binance API response
        if self.mock:
            return self._simulate_mock_order(symbol, side, order_type, quantity, price, stop_price)

        params = {
            "symbol": symbol,
            "side": side,
            "type": order_type,
            "quantity": str(quantity),
        }

        # Handle specific order type requirements
        if order_type == "LIMIT":
            params["price"] = str(price)
            params["timeInForce"] = "GTC"  # Good 'Til Cancelled default
        elif order_type == "STOP_LIMIT":
            params["price"] = str(price)
            params["stopPrice"] = str(stop_price)
            params["timeInForce"] = "GTC"
            # Note: Binance Futures STOP_LIMIT requires the standard type STOP or STOP_MARKET/TAKE_PROFIT/etc.
            # In Binance Futures REST API, a STOP-LIMIT order is placed with:
            # type="STOP" or "TAKE_PROFIT" and providing price + stopPrice.
            # Let's map "STOP_LIMIT" order type to "STOP" for Binance Futures API.
            params["type"] = "STOP"

        logger.info("Placing %s order for %s: %s %s units", order_type, symbol, side, quantity)
        
        # Place signed POST request to /fapi/v1/order
        response = self._request("POST", "/fapi/v1/order", params=params, signed=True)
        
        logger.info("Order placed successfully. Order ID: %s, Status: %s", response.get("orderId"), response.get("status"))
        return response

    def _simulate_mock_order(self, symbol: str, side: str, order_type: str, quantity: float, price: float = None, stop_price: float = None) -> dict:
        """
        Simulates an order response for development and testing without real credentials.
        """
        logger.info("[MOCK] Simulating order placement: %s %s %s of %s (price: %s, stopPrice: %s)", 
                    side, order_type, quantity, symbol, price, stop_price)
        
        simulated_order_id = int(time.time() * 1000)
        
        # For MARKET orders, simulate immediate fill
        if order_type == "MARKET":
            status = "FILLED"
            avg_price = price if price else 50000.0  # arbitrary baseline price
            executed_qty = quantity
        else:
            status = "NEW"
            avg_price = 0.0
            executed_qty = 0.0
            
        response = {
            "orderId": simulated_order_id,
            "clientOrderId": f"mock_{simulated_order_id}",
            "symbol": symbol,
            "status": status,
            "clientOrderId": f"mock_{simulated_order_id}",
            "price": str(price) if price else "0.0",
            "avgPrice": str(avg_price),
            "origQty": str(quantity),
            "executedQty": str(executed_qty),
            "cumQty": str(executed_qty),
            "cumQuote": str(executed_qty * (price if price else avg_price)) if status == "FILLED" else "0.0",
            "timeInForce": "GTC" if order_type != "MARKET" else "GTC",
            "type": order_type,
            "reduceOnly": False,
            "closePosition": False,
            "side": side,
            "positionSide": "BOTH",
            "stopPrice": str(stop_price) if stop_price else "0.0",
            "workingType": "CONTRACT_PRICE",
            "priceProtect": False,
            "origType": order_type,
            "updateTime": int(time.time() * 1000)
        }
        
        logger.info("[MOCK] Order placed successfully. Order ID: %s, Status: %s", response.get("orderId"), response.get("status"))
        return response
