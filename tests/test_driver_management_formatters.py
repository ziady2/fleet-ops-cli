"""Tests for driver management formatters."""

from fleet_ops.driver_management_formatters import (
    driver_to_csv,
    driver_to_json_report,
    format_driver,
    format_driver_compact,
    format_driver_diff,
    format_driver_summary,
    format_driver_table,
    format_status_badge,
)


class TestFormatSingle:
    def test_basic_format(self):
        item = {"id": "abc123", "license_number": "test", "license_type": "val"}
        result = format_driver(item)
        assert "abc123" in result

    def test_verbose(self):
        item = {"id": "abc123", "license_number": "v", "license_type": "v", "name": "v", "phone": "v"}
        result = format_driver(item, verbose=True)
        assert len(result) > 0


class TestTable:
    def test_basic_table(self):
        items = [{"id": "1", "license_number": "v0", "license_type": "v1", "name": "v2", "phone": "v3"}]
        result = format_driver_table(items)
        assert "v0" in result

    def test_empty(self):
        result = format_driver_table([])
        assert "No" in result


class TestSummary:
    def test_with_data(self):
        items = [
            {"license_class": "cat_a", "experience_years": 10},
            {"license_class": "cat_a", "experience_years": 20},
            {"license_class": "cat_b", "experience_years": 30},
        ]
        result = format_driver_summary(items)
        assert "Total records: 3" in result

    def test_empty(self):
        result = format_driver_summary([])
        assert "No data" in result


class TestCsv:
    def test_basic_csv(self):
        items = [{"id": "1", "license_number": "val"}]
        result = driver_to_csv(items)
        assert "val" in result

    def test_empty(self):
        result = driver_to_csv([])
        assert result == ""


class TestJsonReport:
    def test_with_meta(self):
        items = [{"id": "1"}]
        result = driver_to_json_report(items)
        assert "generated_at" in result

    def test_without_meta(self):
        result = driver_to_json_report([{"id": "1"}], include_meta=False)
        assert "generated_at" not in result


class TestCompact:
    def test_compact_format(self):
        item = {"id": "abcd1234xyz", "license_number": "test", "driver_status": "active"}
        result = format_driver_compact(item)
        assert "abcd1234" in result


class TestDiff:
    def test_with_changes(self):
        result = format_driver_diff({"name": "old"}, {"name": "new"})
        assert "Changes" in result

    def test_no_changes(self):
        item = {"name": "same"}
        result = format_driver_diff(item, item)
        assert "No changes" in result


class TestStatusBadge:
    def test_known_status(self):
        assert format_status_badge("active") == "[ACTIVE]"

    def test_unknown_status(self):
        result = format_status_badge("custom")
        assert "CUSTOM" in result
