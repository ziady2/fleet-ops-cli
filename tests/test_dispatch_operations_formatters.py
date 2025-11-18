"""Tests for dispatch operations formatters."""

from fleet_ops.dispatch_operations_formatters import (
    dispatch_to_csv,
    dispatch_to_json_report,
    format_dispatch,
    format_dispatch_compact,
    format_dispatch_diff,
    format_dispatch_summary,
    format_dispatch_table,
    format_status_badge,
)


class TestFormatSingle:
    def test_basic_format(self):
        item = {"id": "abc123", "destination": "test", "driver_id": "val"}
        result = format_dispatch(item)
        assert "abc123" in result

    def test_verbose(self):
        item = {"id": "abc123", "destination": "v", "driver_id": "v", "order_number": "v", "vehicle_id": "v"}
        result = format_dispatch(item, verbose=True)
        assert len(result) > 0


class TestTable:
    def test_basic_table(self):
        items = [{"id": "1", "destination": "v0", "driver_id": "v1", "order_number": "v2", "vehicle_id": "v3"}]
        result = format_dispatch_table(items)
        assert "v0" in result

    def test_empty(self):
        result = format_dispatch_table([])
        assert "No" in result


class TestSummary:
    def test_with_data(self):
        items = [
            {"priority": "cat_a", "estimated_duration_hours": 10},
            {"priority": "cat_a", "estimated_duration_hours": 20},
            {"priority": "cat_b", "estimated_duration_hours": 30},
        ]
        result = format_dispatch_summary(items)
        assert "Total records: 3" in result

    def test_empty(self):
        result = format_dispatch_summary([])
        assert "No data" in result


class TestCsv:
    def test_basic_csv(self):
        items = [{"id": "1", "destination": "val"}]
        result = dispatch_to_csv(items)
        assert "val" in result

    def test_empty(self):
        result = dispatch_to_csv([])
        assert result == ""


class TestJsonReport:
    def test_with_meta(self):
        items = [{"id": "1"}]
        result = dispatch_to_json_report(items)
        assert "generated_at" in result

    def test_without_meta(self):
        result = dispatch_to_json_report([{"id": "1"}], include_meta=False)
        assert "generated_at" not in result


class TestCompact:
    def test_compact_format(self):
        item = {"id": "abcd1234xyz", "destination": "test", "dispatch_status": "active"}
        result = format_dispatch_compact(item)
        assert "abcd1234" in result


class TestDiff:
    def test_with_changes(self):
        result = format_dispatch_diff({"name": "old"}, {"name": "new"})
        assert "Changes" in result

    def test_no_changes(self):
        item = {"name": "same"}
        result = format_dispatch_diff(item, item)
        assert "No changes" in result


class TestStatusBadge:
    def test_known_status(self):
        assert format_status_badge("active") == "[ACTIVE]"

    def test_unknown_status(self):
        result = format_status_badge("custom")
        assert "CUSTOM" in result
