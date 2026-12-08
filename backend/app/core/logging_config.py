"""
TelecomPulse Morocco — Logging configuration.
"""
import logging
import sys
from backend.app.core.config import settings


def setup_logging() -> logging.Logger:
    level = getattr(logging, settings.log_level.upper(), logging.INFO)
    fmt = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
    logging.basicConfig(
        level=level,
        format=fmt,
        handlers=[logging.StreamHandler(sys.stdout)],
        force=True,
    )
    # Quieten noisy libraries
    for lib in ("httpx", "httpcore", "urllib3", "mlflow.tracking"):
        logging.getLogger(lib).setLevel(logging.WARNING)
    return logging.getLogger("telecompulse")


logger = setup_logging()
