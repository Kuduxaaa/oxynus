import logging
import sys

from app.config import settings
from app.core.tracing import TraceFilter


def setup_logger(name: str) -> logging.Logger:
    """
    Setup application logger.

    The logger writes through its own handler and does not propagate to the
    root logger, so a library that configures the root logger (the MCP SDK
    calls `logging.basicConfig`) cannot print its lines twice.

    Args:
        name: Logger name
        
    Returns:
        Configured logger instance
    """

    logger = logging.getLogger(name)
    
    logger.setLevel(logging.DEBUG if settings.DEBUG else logging.INFO)
    
    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(logging.DEBUG if settings.DEBUG else logging.INFO)
    
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - [%(trace_id)s] %(message)s'
    )
    
    handler.setFormatter(formatter)
    handler.addFilter(TraceFilter())
    logger.addHandler(handler)

    logger.propagate = False

    return logger


logger = setup_logger('app')
