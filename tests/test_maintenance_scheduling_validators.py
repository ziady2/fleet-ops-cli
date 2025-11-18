"""Tests for maintenance scheduling validators."""

import pytest

from fleet_ops.exceptions import ValidationError
from fleet_ops.maintenance_scheduling_validators import (
    check_required_fields,
    sanitize_input,
    validate_batch,
    validate_cost_estimate_range,
    validate_maintenance_data,
    validate_maintenance_type,
    validate_maintenance_type_format,
    validate_numeric_precision,
    validate_references,
    validate_scheduled_date,
    validate_string_length,
    validate_unique_constraint,
    validate_update_data,
)


class TestValidateData:
    def test_valid_data(self):
        data = {"maintenance_type": "val", "priority": "val", "scheduled_date": "val", "vehicle_id": "val"}
        errors = validate_maintenance_data(data)
        assert errors == []

    def test_missing_fields(self):
        errors = validate_maintenance_data({})
        assert len(errors) >= 1

    def test_partial_data(self):
        data = {"maintenance_type": "test"}
        errors = validate_maintenance_data(data)
        assert len(errors) >= 1


class TestFormat:
    def test_valid_format(self):
        assert validate_maintenance_type_format("valid-value") is True

    def test_too_short(self):
        assert validate_maintenance_type_format("x") is False

    def test_too_long(self):
        assert validate_maintenance_type_format("x" * 200) is False

    def test_forbidden_chars(self):
        assert validate_maintenance_type_format("bad<>value") is False


class TestCategory:
    def test_valid_category(self):
        assert validate_maintenance_type("oil_change") is True

    def test_invalid_category(self):
        assert validate_maintenance_type("nonexistent") is False

    def test_case_insensitive(self):
        assert validate_maintenance_type("OIL_CHANGE", strict=False) is True


class TestNumericRange:
    def test_valid_range(self):
        assert validate_cost_estimate_range(100) is True

    def test_negative(self):
        assert validate_cost_estimate_range(-1) is False

    def test_above_max(self):
        assert validate_cost_estimate_range(999999, max_val=100) is False


class TestDateValidation:
    def test_valid_date(self):
        assert validate_scheduled_date("2024-01-15T10:30:00") is True

    def test_invalid_date(self):
        assert validate_scheduled_date("not-a-date") is False


class TestStringLength:
    def test_within_limit(self):
        validate_string_length("field", "short")

    def test_exceeds_limit(self):
        with pytest.raises(ValidationError, match="too long"):
            validate_string_length("field", "x" * 600)


class TestBatch:
    def test_all_valid(self):
        items = [{"maintenance_type": "v", "priority": "v", "scheduled_date": "v", "vehicle_id": "v"}]
        result = validate_batch(items)
        assert result == {}

    def test_some_invalid(self):
        items = [{}]
        result = validate_batch(items)
        assert len(result) >= 1


class TestUpdateData:
    def test_valid_update(self):
        errors = validate_update_data({"notes": "new"}, {"id": "1"})
        assert errors == []

    def test_protected_field(self):
        errors = validate_update_data({"id": "hack"}, {"id": "1"})
        assert any("protected" in e for e in errors)


class TestReferences:
    def test_valid_ref(self):
        errors = validate_references({"driver_id": "d1"}, {"d1"})
        assert errors == []

    def test_invalid_ref(self):
        errors = validate_references({"driver_id": "d999"}, {"d1"})
        assert len(errors) == 1


class TestSanitize:
    def test_strips_whitespace(self):
        result = sanitize_input({"name": "  hello  "})
        assert result["name"] == "hello"


class TestUniqueConstraint:
    def test_unique(self):
        assert validate_unique_constraint([{"name": "a"}], "name", "b") is True

    def test_duplicate(self):
        assert validate_unique_constraint([{"name": "a"}], "name", "a") is False


class TestNumericPrecision:
    def test_rounds(self):
        assert validate_numeric_precision(3.14159, 2) == 3.14

    def test_non_numeric(self):
        with pytest.raises(ValidationError):
            validate_numeric_precision("not_a_number")


class TestRequiredFields:
    def test_all_present(self):
        check_required_fields({"a": 1, "b": 2}, {"a", "b"})

    def test_missing(self):
        with pytest.raises(ValidationError, match="Missing"):
            check_required_fields({"a": 1}, {"a", "b"})
