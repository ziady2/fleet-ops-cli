"""Input validation helpers for fleet operations."""

import html
import re

from .constants import MAX_STRING_LENGTH
from .exceptions import ValidationError

_SCRIPT_TAG_RE = re.compile(r"<\s*script[^>]*>.*?<\s*/\s*script\s*>", re.IGNORECASE | re.DOTALL)
_HTML_TAG_RE = re.compile(r"<[^>]+>")


def sanitize_text(value: str) -> str:
    """Strip HTML/script tags and escape special characters for safe storage."""
    cleaned = _SCRIPT_TAG_RE.sub("", value)
    cleaned = _HTML_TAG_RE.sub("", cleaned)
    cleaned = html.escape(cleaned, quote=True)
    return cleaned.strip()


def sanitize_dict(data: dict, fields: set[str] | None = None) -> dict:
    """Sanitize all string values in a dict (or specific fields only)."""
    sanitized = {}
    for key, val in data.items():
        if isinstance(val, str) and (fields is None or key in fields):
            sanitized[key] = sanitize_text(val)
        else:
            sanitized[key] = val
    return sanitized


def validate_required_fields(data: dict, required: set[str]) -> None:
    """Raise ValidationError if any required fields are missing."""
    missing = required - set(data.keys())
    if missing:
        raise ValidationError(f"Missing required fields: {missing}")


def validate_string_length(
    value: str,
    field_name: str,
    max_length: int = MAX_STRING_LENGTH,
) -> None:
    """Raise ValidationError if string exceeds max length."""
    if len(value) > max_length:
        raise ValidationError(f"{field_name} too long (max {max_length})")


def validate_positive_number(value: float | int, field_name: str) -> None:
    """Raise ValidationError if value is negative."""
    if value < 0:
        raise ValidationError(f"{field_name} cannot be negative")


def validate_enum(value: str, field_name: str, allowed: tuple[str, ...]) -> None:
    """Raise ValidationError if value is not in allowed set."""
    if value not in allowed:
        raise ValidationError(f"Invalid {field_name}: {value}. Must be one of {allowed}")


def validate_plate_number(plate: str) -> None:
    """Validate a vehicle plate number format."""
    validate_string_length(plate, "plate_number", 20)
    if not plate.strip():
        raise ValidationError("plate_number cannot be empty")


def validate_email(email: str) -> None:
    """Basic email format validation."""
    if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
        raise ValidationError(f"Invalid email format: {email}")


def validate_coordinates(lat: float, lon: float) -> None:
    """Validate geographic coordinates."""
    if not (-90 <= lat <= 90):
        raise ValidationError(f"Latitude must be between -90 and 90, got {lat}")
    if not (-180 <= lon <= 180):
        raise ValidationError(f"Longitude must be between -180 and 180, got {lon}")
