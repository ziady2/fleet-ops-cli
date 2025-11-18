"""Tests for tire management formatters."""

from fleet_ops.tire_management_formatters import (
    format_status_badge,
    format_tire,
    format_tire_compact,
    format_tire_diff,
    format_tire_summary,
    format_tire_table,
    tire_to_csv,
    tire_to_json_report,
)


class TestFormatSingle:
    def test_basic_format(self):
        item = {"id": "abc123", "brand": "test", "serial_number": "val"}
        result = format_tire(item)
        assert "abc123" in result

    def test_verbose(self):
        item = {"id": "abc123", "brand": "v", "serial_number": "v", "size": "v", "vehicle_id": "v"}
        result = format_tire(item, verbose=True)
        assert len(result) > 0


class TestTable:
    def test_basic_table(self):
        items = [{"id": "1", "brand": "v0", "serial_number": "v1", "size": "v2", "vehicle_id": "v3"}]
        result = format_tire_table(items)
        assert "v0" in result

    def test_empty(self):
        result = format_tire_table([])
        assert "No" in result


class TestSummary:
    def test_with_data(self):
        items = [
            {"position": "cat_a", "tread_depth_mm": 10},
            {"position": "cat_a", "tread_depth_mm": 20},
            {"position": "cat_b", "tread_depth_mm": 30},
        ]
        result = format_tire_summary(items)
        assert "Total records: 3" in result

    def test_empty(self):
        result = format_tire_summary([])
        assert "No data" in result


class TestCsv:
    def test_basic_csv(self):
        items = [{"id": "1", "brand": "val"}]
        result = tire_to_csv(items)
        assert "val" in result

    def test_empty(self):
        result = tire_to_csv([])
        assert result == ""


class TestJsonReport:
    def test_with_meta(self):
        items = [{"id": "1"}]
        result = tire_to_json_report(items)
        assert "generated_at" in result

    def test_without_meta(self):
        result = tire_to_json_report([{"id": "1"}], include_meta=False)
        assert "generated_at" not in result


class TestCompact:
    def test_compact_format(self):
        item = {"id": "abcd1234xyz", "brand": "test", "tire_status": "active"}
        result = format_tire_compact(item)
        assert "abcd1234" in result


class TestDiff:
    def test_with_changes(self):
        result = format_tire_diff({"name": "old"}, {"name": "new"})
        assert "Changes" in result

    def test_no_changes(self):
        item = {"name": "same"}
        result = format_tire_diff(item, item)
        assert "No changes" in result


class TestStatusBadge:
    def test_known_status(self):
        assert format_status_badge("active") == "[ACTIVE]"

    def test_unknown_status(self):
        result = format_status_badge("custom")
        assert "CUSTOM" in result
