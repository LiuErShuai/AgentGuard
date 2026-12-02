import logging
import re
from collections.abc import Iterator
from contextlib import contextmanager
from logging.handlers import RotatingFileHandler

from app.core.config import Settings


class RedactingFormatter(logging.Formatter):
    credentials = re.compile(
        r"(?i)(\bbearer\s+|\b(?:api[-_]?key|authorization|password|token)\s*[:=]\s*)(?:bearer\s+)?([^\s,;]+)"
    )

    def __init__(self, settings: Settings) -> None:
        super().__init__("%(asctime)s | %(levelname)s | %(module)s | %(message)s")
        self.secrets = sorted(
            {
                secret.get_secret_value()
                for secret in (
                    settings.deepseek_api_key,
                    settings.openai_api_key,
                    settings.agentguard_llm_api_key,
                    settings.agentguard_embedding_api_key,
                )
                if secret and secret.get_secret_value()
            },
            key=len,
            reverse=True,
        )

    def format(self, record: logging.LogRecord) -> str:
        message = super().format(record)
        for secret in self.secrets:
            message = message.replace(secret, "[REDACTED]")
        return self.credentials.sub(r"\1[REDACTED]", message)


@contextmanager
def application_logging(settings: Settings) -> Iterator[logging.Logger]:
    settings.log_dir.mkdir(parents=True, exist_ok=True)
    logger = logging.Logger("agentguard", level=settings.log_level)
    formatter = RedactingFormatter(settings)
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
