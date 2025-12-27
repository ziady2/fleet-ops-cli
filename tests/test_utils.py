import pytest

from fleet_ops.utils import (
    current_timestamp,
    generate_id,
    parse_date,
    truncate_string,
)


class TestUtils:
    def test_generate_id(self):
        id1 = generate_id()
        id2 = generate_id()
        assert id1 != id2
        assert len(id1) == 36

    def test_current_timestamp(self):
        ts = current_timestamp()
        assert "T" in ts
        assert len(ts) > 10

    def test_parse_date_valid(self):
        dt = parse_date("2025-01-15")
        assert dt.year == 2025
        assert dt.month == 1

    def test_parse_date_iso(self):
        dt = parse_date("2025-01-15T10:30:00+00:00")
        assert dt.hour == 10

    def test_parse_date_empty(self):
        with pytest.raises(ValueError, match="Invalid date"):
            parse_date("")

    def test_parse_date_none(self):
        with pytest.raises(ValueError, match="Invalid date"):
            parse_date(None)

    def test_parse_date_invalid(self):
        with pytest.raises(ValueError, match="Cannot parse"):
            parse_date("not-a-date")

    def test_truncate_short(self):
        assert truncate_string("hello", 500) == "hello"

    def test_truncate_long(self):
        result = truncate_string("x" * 600, 500)
        assert len(result) == 500
