"""Utility functions for fleet operations."""

import uuid
from datetime import datetime, timezone


def generate_id() -> str:
    """Generate a unique identifier."""
    return str(uuid.uuid4())


def current_timestamp() -> str:
    """Return the current UTC timestamp in ISO format."""
    return datetime.now(timezone.utc).isoformat()


def parse_date(date_str: str) -> datetime:
    """Parse an ISO-format date string into a datetime object."""
    if not date_str or not isinstance(date_str, str):
        raise ValueError("Invalid date string")
    try:
        return datetime.fromisoformat(date_str)
    except ValueError:
        raise ValueError(f"Cannot parse date: {date_str}")


def truncate_string(value: str, max_length: int = 500) -> str:
    """Truncate a string to max_length characters."""
    if len(value) > max_length:
        return value[:max_length]
    return value

