"""Validators for warehouse operations domain."""

from datetime import datetime

from .exceptions import ValidationError


def validate_warehouse_record_data(data: dict) -> list[str]:
    """Validate all fields of a warehouse_record record and return error messages."""
    errors: list[str] = []
    if not data.get("item_code"):
        errors.append("item_code is required")
    if not data.get("item_name"):
        errors.append("item_name is required")
    if not data.get("quantity"):
        errors.append("quantity is required")
    if not data.get("warehouse_id"):
        errors.append("warehouse_id is required")
    return errors


def validate_item_code_format(value: str) -> bool:
    """Check if item_code follows the expected format."""
    if not isinstance(value, str) or len(value) < 2:
        return False
    if len(value) > 100:
        return False
    forbidden_chars = set("<>{}|\\^~`")
    if any(c in forbidden_chars for c in value):
        return False
    return True


def validate_product_type(value: str, strict: bool = True) -> bool:
    """Validate product_type against allowed values."""
    allowed = {"spare_parts", "packaging", "raw_material", "finished_goods", "returns"}
    if strict:
        return value in allowed
    return value.lower() in {v.lower() for v in allowed}


def validate_stock_level_range(value: float, min_val: float = 0, max_val: float = 999999) -> bool:
    """Check if stock_level falls within acceptable range."""
    if not isinstance(value, (int, float)):
        return False
    return min_val <= value <= max_val


def validate_last_audit_date(value: str) -> bool:
    """Validate last_audit_date is a proper ISO date string."""
    if not isinstance(value, str):
        return False
    try:
        datetime.fromisoformat(value.replace("Z", "+00:00"))
        return True
    except (ValueError, TypeError):
        return False


def validate_string_length(field_name: str, value: str, max_length: int = 500) -> None:
    """Raise ValidationError if string exceeds max length."""
    if isinstance(value, str) and len(value) > max_length:
        raise ValidationError(f"{field_name} too long (max {max_length})")


def validate_batch(items: list[dict]) -> dict[str, list[str]]:
    """Validate a batch of warehouse_record records, returning errors per item."""
    results: dict[str, list[str]] = {}
    for i, item in enumerate(items):
        item_key = item.get("id", f"item_{i}")
        errors = validate_warehouse_record_data(item)
        if errors:
            results[item_key] = errors
    return results


def validate_update_data(data: dict, existing: dict) -> list[str]:
    """Validate update data against existing warehouse_record record."""
    errors: list[str] = []
    protected = {"id", "created_at"}
    for key in data:
        if key in protected:
            errors.append(f"Cannot modify protected field: {key}")
    for key, value in data.items():
        if isinstance(value, str) and len(value) > 500:
            errors.append(f"{key} value too long (max 500)")
    return errors


def validate_references(data: dict, valid_ids: set[str]) -> list[str]:
    """Check that reference fields point to existing entities."""
    errors: list[str] = []
    ref_fields = [k for k in data if k.endswith("_id")]
    for field in ref_fields:
        ref_id = data.get(field)
        if ref_id and ref_id not in valid_ids:
            errors.append(f"{field} references unknown entity: {ref_id}")
    return errors


def sanitize_input(data: dict) -> dict:
    """Strip whitespace and normalize string fields."""
    cleaned: dict = {}
    for key, value in data.items():
        if isinstance(value, str):
            cleaned[key] = value.strip()
        else:
            cleaned[key] = value
    return cleaned


def validate_unique_constraint(items: list[dict], field: str, new_value: str) -> bool:
    """Check that new_value is unique among existing items for the given field."""
    existing_values = {item.get(field) for item in items}
    return new_value not in existing_values


def check_required_fields(data: dict, required: set[str]) -> None:
    """Raise ValidationError if any required field is missing."""
    missing = required - set(data.keys())
    if missing:
        raise ValidationError(f"Missing required fields: {missing}")


def validate_numeric_precision(value: float, decimal_places: int = 2) -> float:
    """Round a numeric value to the specified decimal places."""
    if not isinstance(value, (int, float)):
        raise ValidationError("Value must be numeric")
    return round(float(value), decimal_places)
