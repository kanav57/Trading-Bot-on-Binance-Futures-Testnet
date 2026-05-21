import re

def validate_symbol(symbol: str) -> str:
    """
    Validates the trading pair symbol.
    Must be alphanumeric, non-empty, and usually ends with USDT (or other collateral).
    """
    if not symbol or not isinstance(symbol, str):
        raise ValueError("Symbol must be a non-empty string.")
    
    symbol_clean = symbol.strip().upper()
    
    # Check alphanumeric and reasonable length (e.g. BTCUSDT, ETHUSDT)
    if not symbol_clean.isalnum():
        raise ValueError(f"Symbol '{symbol}' contains invalid characters. Must be alphanumeric.")
    
    if len(symbol_clean) < 3 or len(symbol_clean) > 15:
        raise ValueError(f"Symbol '{symbol_clean}' length must be between 3 and 15 characters.")
    
    return symbol_clean

def validate_side(side: str) -> str:
    """
    Validates order side. Must be BUY or SELL.
    """
    if not side or not isinstance(side, str):
        raise ValueError("Side must be a non-empty string.")
    
    side_clean = side.strip().upper()
    if side_clean not in ("BUY", "SELL"):
        raise ValueError(f"Side must be 'BUY' or 'SELL'. Got: '{side}'")
    
    return side_clean

def validate_type(order_type: str) -> str:
    """
    Validates order type. Must be MARKET, LIMIT, or STOP_LIMIT.
    """
    if not order_type or not isinstance(order_type, str):
        raise ValueError("Order type must be a non-empty string.")
    
    type_clean = order_type.strip().upper()
    valid_types = ("MARKET", "LIMIT", "STOP_LIMIT")
    if type_clean not in valid_types:
        raise ValueError(f"Order type must be one of {valid_types}. Got: '{order_type}'")
    
    return type_clean

def validate_quantity(quantity) -> float:
    """
    Validates quantity is a positive float.
    """
    if quantity is None or str(quantity).strip() == "":
        raise ValueError("Quantity is required.")
        
    try:
        qty = float(quantity)
    except (ValueError, TypeError):
        raise ValueError(f"Quantity must be a valid number. Got: {quantity}")
    
    if qty <= 0:
        raise ValueError(f"Quantity must be greater than 0. Got: {qty}")
        
    return qty

def validate_price(price, is_required: bool = True) -> float | None:
    """
    Validates price is a positive float. Required for LIMIT and STOP_LIMIT orders.
    """
    if price is None or str(price).strip() == "":
        if is_required:
            raise ValueError("Price is required for LIMIT and STOP_LIMIT orders.")
        return None
        
    try:
        p = float(price)
    except (ValueError, TypeError):
        raise ValueError(f"Price must be a valid number. Got: {price}")
    
    if p <= 0:
        raise ValueError(f"Price must be greater than 0. Got: {p}")
        
    return p

def validate_stop_price(stop_price, is_required: bool = True) -> float | None:
    """
    Validates stop price is a positive float. Required for STOP_LIMIT orders.
    """
    if stop_price is None or str(stop_price).strip() == "":
        if is_required:
            raise ValueError("Stop Price is required for STOP_LIMIT orders.")
        return None
        
    try:
        sp = float(stop_price)
    except (ValueError, TypeError):
        raise ValueError(f"Stop Price must be a valid number. Got: {stop_price}")
    
    if sp <= 0:
        raise ValueError(f"Stop Price must be greater than 0. Got: {sp}")
        
    return sp

def validate_order_inputs(symbol: str, side: str, order_type: str, quantity, price=None, stop_price=None) -> dict:
    """
    Consolidates validation for all order inputs and returns a dictionary of clean, validated values.
    """
    valid_symbol = validate_symbol(symbol)
    valid_side = validate_side(side)
    valid_type = validate_type(order_type)
    valid_qty = validate_quantity(quantity)
    
    # Price is required for LIMIT and STOP_LIMIT orders
    price_required = valid_type in ("LIMIT", "STOP_LIMIT")
    valid_price = validate_price(price, is_required=price_required)
    
    # Stop price is required for STOP_LIMIT orders
    stop_required = valid_type == "STOP_LIMIT"
    valid_stop_price = validate_stop_price(stop_price, is_required=stop_required)
    
    return {
        "symbol": valid_symbol,
        "side": valid_side,
        "type": valid_type,
        "quantity": valid_qty,
        "price": valid_price,
        "stopPrice": valid_stop_price
    }
