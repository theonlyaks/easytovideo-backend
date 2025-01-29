
import logging
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path
from functools import lru_cache

@lru_cache()
def get_logger(name: str, log_file: str | None = None, level=logging.INFO):
    """Cached logger factory to prevent multiple instantiations"""
    logger = logging.getLogger(name)
    
    if not logger.hasHandlers():
        logger.propagate = False
        
        # Ensure the logger level is set correctly
        logger.setLevel(level)
        
        # Create and configure console handler with the same level
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(level)  # Set handler level explicitly
        
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)

        if log_file:
            log_path = Path("logs")
            log_path.mkdir(exist_ok=True)
            file_handler = RotatingFileHandler(
                log_path / log_file,
                maxBytes=10485760,
                backupCount=5
            )
            file_handler.setFormatter(formatter)
            logger.addHandler(file_handler)

    return logger

# Create a root logger instance with DEBUG level
root_logger = get_logger("app", level=logging.DEBUG)