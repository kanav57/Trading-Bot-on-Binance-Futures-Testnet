import os
import sys
import argparse
import logging
from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Confirm
import questionary

# Import bot modules
from bot.logging_config import setup_logging
from bot.client import BinanceFuturesClient
from bot.orders import execute_order
from bot.validators import (
    validate_symbol,
    validate_side,
    validate_type,
    validate_quantity,
    validate_price,
    validate_stop_price
)

# Load environment variables from .env if present
load_dotenv()

# Initialize Rich Console
console = Console()

def get_args_parser():
    """Defines and parses CLI options."""
    parser = argparse.ArgumentParser(
        description="Binance Futures Testnet (USDT-M) Trading Bot CLI",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter
    )
    
    # Order parameters
    parser.add_argument("--symbol", type=str, help="Trading pair symbol (e.g. BTCUSDT)")
    parser.add_argument("--side", type=str, choices=["BUY", "SELL"], help="Order side (BUY or SELL)")
    parser.add_argument("--type", type=str, choices=["MARKET", "LIMIT", "STOP_LIMIT"], help="Order type")
    parser.add_argument("--quantity", type=float, help="Order quantity")
    parser.add_argument("--price", type=float, help="Order price (required for LIMIT / STOP_LIMIT)")
    parser.add_argument("--stop-price", type=float, help="Stop price (required for STOP_LIMIT)")
    
    # Utility parameters
    parser.add_argument("--mock", action="store_true", help="Force run in mock simulation mode (no keys required)")
    parser.add_argument("-i", "--interactive", action="store_true", help="Force start the interactive menu interface")
    parser.add_argument("--api-key", type=str, help="Binance Testnet API Key (fallback: BINANCE_API_KEY env)")
    parser.add_argument("--api-secret", type=str, help="Binance Testnet API Secret (fallback: BINANCE_API_SECRET env)")
    
    return parser

# Validators for Questionary prompts
def q_validate_symbol(text):
    if not text.strip():
        return "Symbol cannot be empty."
    try:
        validate_symbol(text)
        return True
    except ValueError as e:
        return str(e)

def q_validate_qty(text):
    try:
        validate_quantity(text)
        return True
    except ValueError as e:
        return str(e)

def q_validate_price(text):
    try:
        validate_price(text, is_required=True)
        return True
    except ValueError as e:
        return str(e)

def q_validate_stop_price(text):
    try:
        validate_stop_price(text, is_required=True)
        return True
    except ValueError as e:
        return str(e)


def run_interactive_menu():
    """Runs the step-by-step interactive questionnaire for order placement."""
    console.print(Panel.fit(
        "[bold cyan]Welcome to the Binance Futures Testnet Trading Bot![/bold cyan]\n"
        "This interactive CLI will guide you to place your order.",
        border_style="cyan"
    ))

    # 1. Credentials retrieval
    api_key = os.getenv("BINANCE_API_KEY")
    api_secret = os.getenv("BINANCE_API_SECRET")
    is_mock = False

    if not api_key or not api_secret:
        console.print("[yellow]Notice: API Credentials not found in environment (.env).[/yellow]")
        choice = questionary.select(
            "How would you like to proceed?",
            choices=[
                "Place a simulated order (MOCK Mode - no keys required)",
                "Enter Binance Testnet API credentials manually"
            ]
        ).ask()

        if choice is None:
            # User canceled
            sys.exit(0)

        if "simulated" in choice:
            is_mock = True
        else:
            api_key = questionary.text("Enter Binance Testnet API Key:").ask()
            api_secret = questionary.password("Enter Binance Testnet API Secret:").ask()
            if not api_key or not api_secret:
                console.print("[bold red]Error: API Key and Secret are required for live trading. Exiting.[/bold red]")
                sys.exit(1)
    else:
        console.print("[green]✓ Loaded Binance Testnet credentials from environment.[/green]")
        run_mode = questionary.select(
            "Select Execution Mode:",
            choices=[
                "LIVE (Execute order on Binance Futures Testnet)",
                "MOCK (Locally simulate order execution)"
            ]
        ).ask()
        
        if run_mode is None:
            sys.exit(0)
            
        if "MOCK" in run_mode:
            is_mock = True

    # 2. Get Symbol
    symbol = questionary.text(
        "Enter trading symbol (e.g. BTCUSDT, ETHUSDT):",
        default="BTCUSDT",
        validate=q_validate_symbol
    ).ask()
    if symbol is None: sys.exit(0)

    # 3. Get Side
    side = questionary.select(
        "Select Side:",
        choices=["BUY", "SELL"]
    ).ask()
    if side is None: sys.exit(0)

    # 4. Get Type
    order_type = questionary.select(
        "Select Order Type:",
        choices=["MARKET", "LIMIT", "STOP_LIMIT"]
    ).ask()
    if order_type is None: sys.exit(0)

    # 5. Get Quantity
    quantity = questionary.text(
        f"Enter Quantity for {symbol} (must be > 0):",
        validate=q_validate_qty
    ).ask()
    if quantity is None: sys.exit(0)
    quantity = float(quantity)

    # 6. Get Price (if LIMIT or STOP_LIMIT)
    price = None
    if order_type in ("LIMIT", "STOP_LIMIT"):
        price_prompt = questionary.text(
            f"Enter Price for {order_type} order:",
            validate=q_validate_price
        ).ask()
        if price_prompt is None: sys.exit(0)
        price = float(price_prompt)

    # 7. Get Stop Price (if STOP_LIMIT)
    stop_price = None
    if order_type == "STOP_LIMIT":
        stop_prompt = questionary.text(
            "Enter Stop Trigger Price:",
            validate=q_validate_stop_price
        ).ask()
        if stop_prompt is None: sys.exit(0)
        stop_price = float(stop_prompt)

    # Confirm placement
    confirm_text = f"Confirm placing {side} {order_type} order of {quantity} {symbol}?"
    if not Confirm.ask(confirm_text, default=True):
        console.print("[yellow]Order aborted by user.[/yellow]")
        sys.exit(0)

    # Initialize client and place order
    client = BinanceFuturesClient(api_key=api_key, api_secret=api_secret, mock=is_mock)
    execute_order(
        client=client,
        symbol=symbol,
        side=side,
        order_type=order_type,
        quantity=quantity,
        price=price,
        stop_price=stop_price
    )


def main():
    # Setup logger. By default logs to trading_bot.log and console
    setup_logging()

    parser = get_args_parser()
    args = parser.parse_args()

    # Determine if we should go to interactive mode:
    # 1. User specified --interactive flag
    # 2. No command line order parameters are provided (e.g. no --symbol, --side, or --type)
    is_interactive = args.interactive or not (args.symbol or args.side or args.type)

    if is_interactive:
        try:
            run_interactive_menu()
        except KeyboardInterrupt:
            console.print("\n[yellow]CLI interrupted. Exiting.[/yellow]")
            sys.exit(0)
    else:
        # Non-interactive CLI Mode
        # Validate that required basic inputs are present
        missing = []
        if not args.symbol: missing.append("--symbol")
        if not args.side: missing.append("--side")
        if not args.type: missing.append("--type")
        if args.quantity is None: missing.append("--quantity")
        
        if missing:
            parser.error(f"Missing required non-interactive arguments: {', '.join(missing)}")
            
        # Initialize credentials
        api_key = args.api_key or os.getenv("BINANCE_API_KEY")
        api_secret = args.api_secret or os.getenv("BINANCE_API_SECRET")
        is_mock = args.mock

        # If keys are missing and mock isn't explicitly set, report error
        if not is_mock and (not api_key or not api_secret):
            console.print(
                "[bold red]Error: API Key and API Secret are required for live execution.[/bold red]\n"
                "Please configure them in a `.env` file, pass them via --api-key/--api-secret, "
                "or run with the --mock flag for simulated testing."
            )
            sys.exit(1)

        # Initialize Client
        client = BinanceFuturesClient(api_key=api_key, api_secret=api_secret, mock=is_mock)
        
        # Place Order
        execute_order(
            client=client,
            symbol=args.symbol,
            side=args.side,
            order_type=args.type,
            quantity=args.quantity,
            price=args.price,
            stop_price=args.stop_price
        )

if __name__ == "__main__":
    main()
