import pytest

from fleet_ops.exceptions import ValidationError
from fleet_ops.validators import (
    validate_coordinates,
    validate_email,
    validate_enum,
    validate_plate_number,
    validate_positive_number,
    validate_required_fields,
    validate_string_length,
)


class TestValidators:
    def test_required_fields_pass(self):
        validate_required_fields({"a": 1, "b": 2}, {"a", "b"})

    def test_required_fields_missing(self):
        with pytest.raises(ValidationError, match="Missing"):
            validate_required_fields({"a": 1}, {"a", "b"})

    def test_string_length_ok(self):
        validate_string_length("short", "field")

    def test_string_length_too_long(self):
        with pytest.raises(ValidationError, match="too long"):
            validate_string_length("x" * 600, "field")

    def test_positive_number_ok(self):
        validate_positive_number(5, "amount")

    def test_positive_number_negative(self):
        with pytest.raises(ValidationError, match="cannot be negative"):
            validate_positive_number(-1, "amount")

    def test_enum_ok(self):
        validate_enum("a", "field", ("a", "b", "c"))

    def test_enum_invalid(self):
        with pytest.raises(ValidationError, match="Invalid"):
            validate_enum("z", "field", ("a", "b", "c"))

    def test_plate_number_ok(self):
        validate_plate_number("ABC-1234")

    def test_plate_number_too_long(self):
        with pytest.raises(ValidationError, match="too long"):
            validate_plate_number("X" * 25)

    def test_plate_number_empty(self):
        with pytest.raises(ValidationError, match="cannot be empty"):
            validate_plate_number("   ")

    def test_email_valid(self):
        validate_email("test@example.com")

    def test_email_invalid(self):
        with pytest.raises(ValidationError, match="Invalid email"):
            validate_email("not-an-email")

    def test_coordinates_valid(self):
        validate_coordinates(45.0, -73.0)

    def test_coordinates_bad_lat(self):
        with pytest.raises(ValidationError, match="Latitude"):
            validate_coordinates(100.0, 0.0)

    def test_coordinates_bad_lon(self):
        with pytest.raises(ValidationError, match="Longitude"):
            validate_coordinates(0.0, 200.0)
