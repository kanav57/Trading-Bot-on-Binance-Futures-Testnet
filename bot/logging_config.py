import logging
from rich.logging import RichHandler

def setup_logging(log_file: str = "trading_bot.log", level: int = logging.INFO):
    """
    Configures logging to output to both:
    1. A log file with detailed timestamps and levels (for auditing).
    2. The console using Rich for visually appealing CLI formatting.
    """
    # Create the root logger
    logger = logging.getLogger()
    logger.setLevel(logging.DEBUG)  # Capture everything, handlers will filter

    # Remove existing handlers to avoid duplicates
    if logger.hasHandlers():
        logger.handlers.clear()

    # 1. File Handler (writes detailed logs down to DEBUG level)
    file_formatter = logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - [%(filename)s:%(lineno)d] - %(message)s"
    )
    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(file_formatter)
    logger.addHandler(file_handler)

    # 2. Console Handler (Rich formatting for pleasant visual logs)
    console_handler = RichHandler(
        level=level,
        rich_tracebacks=True,
        markup=True,
        show_path=False  # Hide file path in console for cleaner UX
    )
    console_formatter = logging.Formatter("%(message)s")
    console_handler.setFormatter(console_formatter)
    logger.addHandler(console_handler)

    # Return the logger configured for the current module context
    module_logger = logging.getLogger("trading_bot")
    module_logger.info("Logging configured. File: %s", log_file)
    return module_logger
