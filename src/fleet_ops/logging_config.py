"""Logging configuration with JSON formatting."""

import json
import logging
import sys
from datetime import datetime, timezone

from .constants import LOG_LEVELS


class JsonFormatter(logging.Formatter):
    """Format log records as JSON lines."""

    def format(self, record: logging.LogRecord) -> str:
        log_entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
        }
        if record.exc_info and record.exc_info[1] is not None:
            log_entry["error_type"] = type(record.exc_info[1]).__name__
        return json.dumps(log_entry, default=str)


def setup_logging(level: str = "INFO", log_file: str | None = None) -> logging.Logger:
    """Configure application logging with JSON formatter."""
    if level not in LOG_LEVELS:
        level = "INFO"
    logger = logging.getLogger("fleet_ops")
    logger.setLevel(getattr(logging, level))
    if not logger.handlers:
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setFormatter(JsonFormatter())
        logger.addHandler(console_handler)
        if log_file:
            file_handler = logging.FileHandler(log_file, encoding="utf-8")
            file_handler.setFormatter(JsonFormatter())
            logger.addHandler(file_handler)
    return logger
