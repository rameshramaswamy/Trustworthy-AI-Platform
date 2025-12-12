import logging
import sys

def setup_logging():
    """Configures application-wide logging."""
    logger = logging.getLogger("aegis_core")
    logger.setLevel(logging.INFO)
    
    # Prevent duplicate logs if re-initialized
    if logger.hasHandlers():
        return logger

    # Console Handler with Standard Formatting
    handler = logging.StreamHandler(sys.stdout)
    formatter = logging.Formatter(
        '[%(asctime)s] [%(levelname)s] [%(module)s] %(message)s'
    )
    handler.setFormatter(formatter)
    logger.addHandler(handler)
    
    return logger

logger = setup_logging()