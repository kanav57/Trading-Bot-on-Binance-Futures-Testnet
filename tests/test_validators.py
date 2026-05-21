import unittest
from bot.validators import (
    validate_symbol,
    validate_side,
    validate_type,
    validate_quantity,
    validate_price,
    validate_stop_price,
    validate_order_inputs
)

class TestValidators(unittest.TestCase):
    
    def test_validate_symbol(self):
        # Valid symbols
        self.assertEqual(validate_symbol("BTCUSDT"), "BTCUSDT")
        self.assertEqual(validate_symbol("btcusdt"), "BTCUSDT")
        self.assertEqual(validate_symbol("  ethusdt  "), "ETHUSDT")
        
        # Invalid symbols
        with self.assertRaises(ValueError):
            validate_symbol("")
        with self.assertRaises(ValueError):
            validate_symbol("BTC-USDT")  # Non-alphanumeric
        with self.assertRaises(ValueError):
            validate_symbol("BT")        # Too short
        with self.assertRaises(ValueError):
            validate_symbol("A" * 20)    # Too long
        with self.assertRaises(ValueError):
            validate_symbol(None)

    def test_validate_side(self):
        # Valid sides
        self.assertEqual(validate_side("BUY"), "BUY")
        self.assertEqual(validate_side("sell"), "SELL")
        
        # Invalid sides
        with self.assertRaises(ValueError):
            validate_side("HOLD")
        with self.assertRaises(ValueError):
            validate_side("")
        with self.assertRaises(ValueError):
            validate_side(None)

    def test_validate_type(self):
        # Valid types
        self.assertEqual(validate_type("MARKET"), "MARKET")
        self.assertEqual(validate_type("limit"), "LIMIT")
        self.assertEqual(validate_type("STOP_LIMIT"), "STOP_LIMIT")
        
        # Invalid types
        with self.assertRaises(ValueError):
            validate_type("TRAILING_STOP")
        with self.assertRaises(ValueError):
            validate_type(None)

    def test_validate_quantity(self):
        # Valid quantities
        self.assertEqual(validate_quantity(1.5), 1.5)
        self.assertEqual(validate_quantity("0.001"), 0.001)
        self.assertEqual(validate_quantity(10), 10.0)
        
        # Invalid quantities
        with self.assertRaises(ValueError):
            validate_quantity(0)
        with self.assertRaises(ValueError):
            validate_quantity(-1.5)
        with self.assertRaises(ValueError):
            validate_quantity("abc")
        with self.assertRaises(ValueError):
            validate_quantity(None)

    def test_validate_price(self):
        # Valid prices
        self.assertEqual(validate_price(30000.5, is_required=True), 30000.5)
        self.assertEqual(validate_price("30000.5", is_required=True), 30000.5)
        
        # Optional check
        self.assertIsNone(validate_price(None, is_required=False))
        self.assertIsNone(validate_price(" ", is_required=False))
        
        # Invalid prices
        with self.assertRaises(ValueError):
            validate_price(0, is_required=True)
        with self.assertRaises(ValueError):
            validate_price(-5, is_required=True)
        with self.assertRaises(ValueError):
            validate_price(None, is_required=True)
        with self.assertRaises(ValueError):
            validate_price("abc", is_required=True)

    def test_validate_stop_price(self):
        # Valid stop prices
        self.assertEqual(validate_stop_price(29000.0, is_required=True), 29000.0)
        self.assertEqual(validate_stop_price("29000.0", is_required=True), 29000.0)
        
        # Optional check
        self.assertIsNone(validate_stop_price(None, is_required=False))
        
        # Invalid stop prices
        with self.assertRaises(ValueError):
            validate_stop_price(0, is_required=True)
        with self.assertRaises(ValueError):
            validate_stop_price(-50, is_required=True)
        with self.assertRaises(ValueError):
            validate_stop_price(None, is_required=True)

    def test_validate_order_inputs_market(self):
        # Market order doesn't require price or stop price
        inputs = validate_order_inputs("BTCUSDT", "BUY", "MARKET", 0.05)
        self.assertEqual(inputs["symbol"], "BTCUSDT")
        self.assertEqual(inputs["side"], "BUY")
        self.assertEqual(inputs["type"], "MARKET")
        self.assertEqual(inputs["quantity"], 0.05)
        self.assertIsNone(inputs["price"])
        self.assertIsNone(inputs["stopPrice"])

    def test_validate_order_inputs_limit(self):
        # Limit order requires price
        inputs = validate_order_inputs("BTCUSDT", "SELL", "LIMIT", 0.05, price=31000.0)
        self.assertEqual(inputs["price"], 31000.0)
        self.assertIsNone(inputs["stopPrice"])
        
        with self.assertRaises(ValueError):
            validate_order_inputs("BTCUSDT", "SELL", "LIMIT", 0.05, price=None)

    def test_validate_order_inputs_stop_limit(self):
        # Stop limit requires price and stop price
        inputs = validate_order_inputs("BTCUSDT", "BUY", "STOP_LIMIT", 0.05, price=30500.0, stop_price=30000.0)
        self.assertEqual(inputs["price"], 30500.0)
        self.assertEqual(inputs["stopPrice"], 30000.0)
        
        with self.assertRaises(ValueError):
            validate_order_inputs("BTCUSDT", "BUY", "STOP_LIMIT", 0.05, price=30500.0, stop_price=None)


if __name__ == "__main__":
    unittest.main()
