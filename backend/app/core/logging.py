import logging
from collections.abc import Iterator
from contextlib import contextmanager
from logging.handlers import RotatingFileHandler

from app.core.config import Settings


@contextmanager
def application_logging(settings: Settings) -> Iterator[logging.Logger]:
    settings.log_dir.mkdir(parents=True, exist_ok=True)
    logger = logging.Logger("agentguard", level=settings.log_level)
    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(module)s | %(message)s"
    )
    file_handler = RotatingFileHandler(
        settings.log_dir / "agentguard.log",
        maxBytes=5 * 1024 * 1024,
        backupCount=3,
        encoding="utf-8",
    )
    handlers = (logging.StreamHandler(), file_handler)
    for handler in handlers:
        handler.setFormatter(formatter)
        logger.addHandler(handler)
    try:
        yield logger
    finally:
        for handler in handlers:
            logger.removeHandler(handler)
            handler.close()
