import logging
from rich.logging import RichHandler

def get_logger(name: str):
    """
    Returns a logger with rich formatting.
    """
    logging.basicConfig(
        level="INFO",
        format="%(message)s",
        datefmt="[%X]",
        handlers=[RichHandler(rich_tracebacks=True)]
    )
    return logging.getLogger(name)

log = get_logger(__name__)
