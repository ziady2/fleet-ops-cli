"""Application configuration management."""

import os

from .constants import (
    DEFAULT_PAGE_SIZE,
    DEFAULT_RATE_LIMIT_MAX,
    DEFAULT_RATE_LIMIT_WINDOW,
    MAX_PAGE_SIZE,
    MAX_STRING_LENGTH,
)
from .exceptions import ConfigurationError


class Config:
    """Central configuration for fleet operations."""

    def __init__(self) -> None:
        self.secret_key: str = os.environ.get("SECRET_KEY", "")
        self.api_key: str = os.environ.get("API_KEY", "")
        self.storage_path: str = os.environ.get("STORAGE_PATH", "./data")
        self.log_level: str = os.environ.get("LOG_LEVEL", "INFO")
        self.log_file: str = os.environ.get("LOG_FILE", "fleet_ops.log")
        self.page_size: int = int(os.environ.get("PAGE_SIZE", str(DEFAULT_PAGE_SIZE)))
        self.max_page_size: int = MAX_PAGE_SIZE
        self.max_string_length: int = MAX_STRING_LENGTH
        self.rate_limit_window: int = int(os.environ.get("RATE_LIMIT_WINDOW", str(DEFAULT_RATE_LIMIT_WINDOW)))
        self.rate_limit_max: int = int(os.environ.get("RATE_LIMIT_MAX", str(DEFAULT_RATE_LIMIT_MAX)))
        self.enable_audit: bool = os.environ.get("ENABLE_AUDIT", "true").lower() == "true"
        self.enable_metrics: bool = os.environ.get("ENABLE_METRICS", "true").lower() == "true"
        self.backup_enabled: bool = os.environ.get("BACKUP_ENABLED", "false").lower() == "true"
        self.backup_interval: int = int(os.environ.get("BACKUP_INTERVAL", "3600"))
        origins_raw = os.environ.get("ALLOWED_ORIGINS", "")
        self.allowed_origins: list[str] = [o.strip() for o in origins_raw.split(",") if o.strip()]

    def validate(self) -> None:
        """Validate that required configuration is present."""
        if not self.secret_key:
            raise ConfigurationError("SECRET_KEY is required")
        if not self.api_key:
            raise ConfigurationError("API_KEY is required")
        if self.page_size < 1 or self.page_size > self.max_page_size:
            raise ConfigurationError(f"PAGE_SIZE must be between 1 and {self.max_page_size}")
        if self.rate_limit_window < 1:
            raise ConfigurationError("RATE_LIMIT_WINDOW must be positive")
        if self.rate_limit_max < 1:
            raise ConfigurationError("RATE_LIMIT_MAX must be positive")

    def to_dict(self) -> dict:
        """Convert configuration to a dictionary for manager use."""
        return {
            "secret_key": self.secret_key,
            "api_key": self.api_key,
            "storage_path": self.storage_path,
            "log_level": self.log_level,
            "log_file": self.log_file,
            "page_size": self.page_size,
            "max_page_size": self.max_page_size,
            "max_string_length": self.max_string_length,
            "rate_limit_window": self.rate_limit_window,
            "rate_limit_max": self.rate_limit_max,
            "enable_audit": self.enable_audit,
            "enable_metrics": self.enable_metrics,
            "backup_enabled": self.backup_enabled,
            "backup_interval": self.backup_interval,
            "allowed_origins": self.allowed_origins,
        }

    def is_origin_allowed(self, origin: str) -> bool:
        """Check if the given origin is in the allowed list."""
        if not self.allowed_origins:
            return False
        return origin in self.allowed_origins
