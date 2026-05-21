import logging
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich import box

from bot.validators import validate_order_inputs
from bot.client import BinanceFuturesClient, BinanceError, BinanceAPIError, BinanceNetworkError

logger = logging.getLogger("trading_bot.orders")
console = Console()

def get_friendly_error_message(err: BinanceAPIError) -> str:
    """
    Translates common raw Binance API error codes into friendly human-readable descriptions.
    """
    if err.code == -2019:
        return (
            "[bold yellow]Insufficient Margin / Account Balance[/bold yellow]\n\n"
            "Your Binance testnet account does not have enough free USDT margin to place this order.\n"
            "• [cyan]Action:[/cyan] Try placing the order with a much smaller quantity (e.g. 0.001 BTCUSDT).\n"
            "• [cyan]Action:[/cyan] Top up your USDT testnet balance using the Faucet on the Testnet Web UI."
        )
    elif err.code == -4120:
        return (
            "[bold yellow]Unsupported Order Type[/bold yellow]\n\n"
            "Binance Futures requires advanced conditional orders (like STOP-LIMIT) to be placed\n"
            "via the separate Algo Order endpoints rather than the standard order endpoint.\n"
            "• [cyan]Action:[/cyan] Try placing a standard LIMIT or MARKET order instead."
        )
    elif err.code == -1013:
        return (
            "[bold yellow]Filter Failure (Invalid Size/Price)[/bold yellow]\n\n"
            "The quantity or price you entered does not meet the exchange's minimum/maximum requirements\n"
            "or step-size precision rules.\n"
            "• [cyan]Action:[/cyan] Check the symbol details on Binance and try again with standard parameters."
        )
    elif err.code == -1021:
        return (
            "[bold yellow]Request Timestamp Expired[/bold yellow]\n\n"
            "Your system clock is out of sync with the Binance servers.\n"
            "• [cyan]Action:[/cyan] Ensure your Windows Time is synchronized with an internet time server (time.windows.com)."
        )
    elif err.code == -2010:
        return (
            "[bold yellow]Account Has Insufficient Balance[/bold yellow]\n\n"
            "The account does not have enough available balance to execute this trade."
        )
    
    # Fallback to standard error message
    return f"[bold red]API Error Code {err.code}:[/bold red] {err.message}"


def print_request_summary(inputs: dict, is_mock: bool):
    """Prints a beautiful request summary to the terminal before placing the order."""
    table = Table(show_header=False, box=box.ROUNDED, expand=True, title_style="bold cyan")
    table.add_column("Property", style="bold white", width=15)
    table.add_column("Value", style="cyan")

    table.add_row("Symbol", inputs["symbol"])
    table.add_row("Side", f"[green]{inputs['side']}[/green]" if inputs['side'] == 'BUY' else f"[red]{inputs['side']}[/red]")
    table.add_row("Type", inputs["type"])
    table.add_row("Quantity", str(inputs["quantity"]))
    
    price_val = f"${inputs['price']:.2f}" if inputs["price"] is not None else "N/A"
    table.add_row("Price", price_val)
    
    stop_price_val = f"${inputs['stopPrice']:.2f}" if inputs["stopPrice"] is not None else "N/A"
    table.add_row("Stop Price", stop_price_val)
    
    table.add_row("Mode", "[yellow]MOCK (Simulated)[/yellow]" if is_mock else "[green]LIVE Testnet[/green]")

    panel = Panel(
        table,
        title="[bold yellow]Order Request Summary[/bold yellow]",
        border_style="yellow" if is_mock else "green",
        expand=False,
        width=50
    )
    console.print(panel)

def print_response_details(response: dict, is_mock: bool):
    """Prints a beautiful execution report from the API response payload."""
    table = Table(show_header=False, box=box.ROUNDED, expand=True)
    table.add_column("Property", style="bold white", width=15)
    table.add_column("Value", style="green")

    order_id = response.get("orderId", "N/A")
    status = response.get("status", "N/A")
    
    # Executed qty vs original qty
    exec_qty = response.get("executedQty", "0.0")
    orig_qty = response.get("origQty", "0.0")
    qty_str = f"{exec_qty} / {orig_qty}"
    
    # Average execution price if available
    avg_price = response.get("avgPrice", "0.0")
    try:
        avg_price_val = float(avg_price)
        avg_price_str = f"${avg_price_val:.2f}" if avg_price_val > 0 else "N/A"
    except (ValueError, TypeError):
        avg_price_str = str(avg_price)

    table.add_row("Order ID", str(order_id))
    table.add_row("Status", f"[bold green]{status}[/bold green]" if status == "FILLED" else f"[bold yellow]{status}[/bold yellow]")
    table.add_row("Executed Qty", qty_str)
    table.add_row("Avg Price", avg_price_str)
    table.add_row("Symbol", response.get("symbol", "N/A"))

    title = "[bold green]Order Response Details (Success)[/bold green]" if not is_mock else "[bold yellow]Order Response Details (Mock Success)[/bold yellow]"
    panel = Panel(
        table,
        title=title,
        border_style="green" if not is_mock else "yellow",
        expand=False,
        width=50
    )
    console.print(panel)

def execute_order(
    client: BinanceFuturesClient,
    symbol: str,
    side: str,
    order_type: str,
    quantity,
    price=None,
    stop_price=None
) -> dict | None:
    """
    Coordinates validating arguments, executing the trade on the client,
    logging details, and printing reports to CLI.
    """
    # 1. Input validation
    try:
        validated_inputs = validate_order_inputs(
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=quantity,
            price=price,
            stop_price=stop_price
        )
    except ValueError as e:
        logger.error("Validation error: %s", str(e))
        console.print(Panel(f"[bold red]Validation Error:[/bold red]\n{str(e)}", border_style="red", expand=False, width=60))
        return None

    # 2. Print order summary
    print_request_summary(validated_inputs, is_mock=client.mock)

    # 3. Execute order via client
    try:
        response = client.place_order(
            symbol=validated_inputs["symbol"],
            side=validated_inputs["side"],
            order_type=validated_inputs["type"],
            quantity=validated_inputs["quantity"],
            price=validated_inputs["price"],
            stop_price=validated_inputs["stopPrice"]
        )
        
        # 4. Print response summary
        print_response_details(response, is_mock=client.mock)
        return response

    except BinanceAPIError as e:
        logger.error("Failed to execute order: %s", str(e))
        friendly_msg = get_friendly_error_message(e)
        console.print(Panel(
            friendly_msg,
            title="[bold red]Order Rejected by Binance[/bold red]",
            border_style="red",
            expand=False,
            width=65
        ))
        return None
    except BinanceError as e:
        # Custom Binance client/network exceptions
        logger.error("Failed to execute order: %s", str(e))
        console.print(Panel(f"[bold red]Order Placement Failed[/bold red]\n{str(e)}", border_style="red", expand=False, width=65))
        return None
    except Exception as e:
        # Fallback for unexpected system exceptions
        logger.exception("Unexpected error occurred while processing order")
        console.print(Panel(f"[bold red]Unexpected Error[/bold red]\n{str(e)}", border_style="red", expand=False, width=65))
        return None

