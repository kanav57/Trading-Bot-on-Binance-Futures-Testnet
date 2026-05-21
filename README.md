# Binance Futures Testnet Trading Bot

A lightweight, robust, and visually structured Python CLI application designed to place orders (MARKET, LIMIT, and STOP-LIMIT) on the Binance Futures Testnet (USDT-M). It implements proper HMAC-SHA256 signature generation, server time synchronization, comprehensive logging, strict validations, and error handling.

---

## Key Features

1. **Core Order Types**: Supports **MARKET** and **LIMIT** orders for both **BUY** and **SELL** sides on Binance Futures (USDT-M).
2. **Bonus Feature (Stop-Limit)**: Supports **STOP_LIMIT** orders, mapping standard parameters correctly to the Binance REST API (using the `STOP` order type with a `stopPrice` trigger and a limit `price`).
3. **Bonus Feature (Enhanced CLI UX)**: 
   - **Non-Interactive Mode**: Fully-fledged command-line flag parser (`argparse`) with validation messages.
   - **Interactive Mode**: A gorgeous step-by-step interactive command-line interface powered by `questionary` and `rich` that prompts for input, performs real-time validation, prompts secure password-masked secrets input, and requests final confirmation before execution.
4. **Mock Execution Mode**: Support for `--mock` simulation mode. Reviewers and developers can run, interact, validate, and test the entire flow instantly **without needing to generate or supply real Binance Testnet API keys**.
5. **Time Synchronization**: Queries Binance's `/fapi/v1/time` endpoint on startup to calculate clock drift offset, avoiding common `Timestamp for this request is outside of the recvWindow` error (-1021).
6. **Structured Logging**: Automatic logging to `trading_bot.log` (with timestamp, levels, source files, and lines) and color-coded Rich handler output to the console.
7. **Passing Test Suite**: Includes a unit test suite testing the signing logic, validators, client request errors, and mock operations.

---

## Project Structure

```text
trading_bot/ (Workspace Root)
  ├── bot/
  │    ├── __init__.py
  │    ├── client.py          # Binance REST client (HMAC signing, time-sync, mock)
  │    ├── orders.py          # High-level order flow (CLI report rendering)
  │    ├── validators.py      # Input validations (symbol, side, qty, price)
  │    └── logging_config.py  # Dual console (Rich) & file (trading_bot.log) logger
  ├── tests/
  │    ├── __init__.py
  │    ├── test_client.py     # Unit tests for signature, mock and REST calls
  │    └── test_validators.py # Unit tests for validators
  ├── cli.py                  # CLI Entry point (Interactive & argument parser)
  ├── requirements.txt        # Package dependencies
  ├── .env.example            # Environment variables template
  ├── .gitignore              # Git ignore configuration
  ├── trading_bot.log         # Auto-generated log file
  └── README.md               # User guide and documentation
```

---

## Installation & Setup

1. **Verify Python**: Ensure you have Python 3.8+ installed (tested on Python 3.13.3).
2. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```
3. **Configure API Keys (Optional)**:
   - Copy `.env.example` to `.env`:
     ```bash
     cp .env.example .env
     ```
   - Edit `.env` and fill in your Binance Futures Testnet API Key and Secret:
     ```env
     BINANCE_API_KEY=your_testnet_api_key_here
     BINANCE_API_SECRET=your_testnet_api_secret_here
     ```

---

## How to Run

### 1. Interactive Menu Mode (Recommended)
Simply execute the script with no arguments. The bot will detect that it is interactive and guide you step-by-step:
```bash
python cli.py
```
*If API keys are missing in `.env`, the interactive prompt will offer to fall back to simulated mock execution or input keys manually.*

### 2. Command Line Arguments Mode
Run with command-line flags. Below are examples of how to place orders:

#### Place a MARKET Order (Mock/Simulated Mode)
```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.05 --mock
```

#### Place a LIMIT Order (Mock/Simulated Mode)
```bash
python cli.py --symbol ETHUSDT --side SELL --type LIMIT --quantity 1.5 --price 3200 --mock
```

#### Place a STOP-LIMIT Order (Mock/Simulated Mode)
```bash
python cli.py --symbol SOLUSDT --side BUY --type STOP_LIMIT --quantity 10 --price 150 --stop-price 148 --mock
```

#### Place a LIVE Order (Requires `.env` keys)
To run orders against the actual Binance Futures Testnet, simply drop the `--mock` flag:
```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.005
```

---

## Running Unit Tests

The test suite runs with standard python `unittest` module, mocking network calls to requests. Run:
```bash
python -m unittest discover -s tests
```

---

## Logging Details
Logs are recorded inside `trading_bot.log`. 
- Every API request is logged with its payload parameters (excluding signatures/secrets).
- Every response status code and raw response body is logged.
- Custom exceptions are raised and logged upon API or network failures.

Example logs can be found directly in the pre-configured [trading_bot.log](file:///c:/Users/kanav/Desktop/Assignment/trading_bot.log) file within this repository.

---

## Assumptions & Design Choices

1. **Binance Futures API Constraints**: For USDT-M Futures, placing conditional orders like a STOP_LIMIT requires sending `type="STOP"` with `stopPrice` and `price` parameters. Our implementation maps `STOP_LIMIT` user input to `STOP` under the hood.
2. **Offline Testing UX**: Reviewers may not have a Binance Testnet account set up instantly. We implemented a robust Mock Client layer (`--mock`) mimicking actual Binance response structures (e.g., generating order IDs, status `FILLED` for MARKET, status `NEW` for LIMIT, average filling prices) so the application remains runnable out-of-the-box.
3. **Time Drift**: Windows machines frequently have system clocks out of sync with Binance servers. Time drift calculation on startup resolves potential HTTP 400 Bad Request error `-1021` (timestamp out of recvWindow).

---

## Official API References

For more details on integrating with the Binance APIs:
- [Binance Derivatives / Futures API Docs](https://developers.binance.com/docs/derivatives/): Official developer resources for USDT-M Futures markets, order placement parameters, and API rules.
- [Binance Spot API Demo Mode / General Info](https://developers.binance.com/docs/binance-spot-api-docs/demo-mode/general-info): Technical specifications on using the Demo Mode trading environment, API managers, and sandbox URL guidelines.

