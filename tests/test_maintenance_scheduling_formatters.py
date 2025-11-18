"""Tests for maintenance scheduling formatters."""

from fleet_ops.maintenance_scheduling_formatters import (
    format_maintenance,
    format_maintenance_compact,
    format_maintenance_diff,
    format_maintenance_summary,
    format_maintenance_table,
    format_status_badge,
    maintenance_to_csv,
    maintenance_to_json_report,
)


class TestFormatSingle:
    def test_basic_format(self):
        item = {"id": "abc123", "maintenance_type": "test", "priority": "val"}
        result = format_maintenance(item)
        assert "abc123" in result

    def test_verbose(self):
        item = {"id": "abc123", "maintenance_type": "v", "priority": "v", "scheduled_date": "v", "vehicle_id": "v"}
        result = format_maintenance(item, verbose=True)
        assert len(result) > 0


class TestTable:
    def test_basic_table(self):
        items = [{"id": "1", "maintenance_type": "v0", "priority": "v1", "scheduled_date": "v2", "vehicle_id": "v3"}]
        result = format_maintenance_table(items)
        assert "v0" in result

    def test_empty(self):
        result = format_maintenance_table([])
        assert "No" in result


class TestSummary:
    def test_with_data(self):
        items = [
            {"maintenance_type": "cat_a", "cost_estimate": 10},
            {"maintenance_type": "cat_a", "cost_estimate": 20},
            {"maintenance_type": "cat_b", "cost_estimate": 30},
        ]
        result = format_maintenance_summary(items)
        assert "Total records: 3" in result

    def test_empty(self):
        result = format_maintenance_summary([])
        assert "No data" in result


class TestCsv:
    def test_basic_csv(self):
        items = [{"id": "1", "maintenance_type": "val"}]
        result = maintenance_to_csv(items)
        assert "val" in result

    def test_empty(self):
        result = maintenance_to_csv([])
        assert result == ""


class TestJsonReport:
    def test_with_meta(self):
        items = [{"id": "1"}]
        result = maintenance_to_json_report(items)
        assert "generated_at" in result

    def test_without_meta(self):
        result = maintenance_to_json_report([{"id": "1"}], include_meta=False)
        assert "generated_at" not in result


class TestCompact:
    def test_compact_format(self):
        item = {"id": "abcd1234xyz", "maintenance_type": "test", "maintenance_status": "active"}
        result = format_maintenance_compact(item)
        assert "abcd1234" in result


class TestDiff:
    def test_with_changes(self):
        result = format_maintenance_diff({"name": "old"}, {"name": "new"})
        assert "Changes" in result

    def test_no_changes(self):
        item = {"name": "same"}
        result = format_maintenance_diff(item, item)
        assert "No changes" in result


class TestStatusBadge:
    def test_known_status(self):
        assert format_status_badge("active") == "[ACTIVE]"

    def test_unknown_status(self):
        result = format_status_badge("custom")
        assert "CUSTOM" in result
