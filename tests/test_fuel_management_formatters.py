"""Tests for fuel management formatters."""

from fleet_ops.fuel_management_formatters import (
    format_fuel_record,
    format_fuel_record_compact,
    format_fuel_record_diff,
    format_fuel_record_summary,
    format_fuel_record_table,
    format_status_badge,
    fuel_record_to_csv,
    fuel_record_to_json_report,
)


class TestFormatSingle:
    def test_basic_format(self):
        item = {"id": "abc123", "cost": "test", "fuel_type": "val"}
        result = format_fuel_record(item)
        assert "abc123" in result

    def test_verbose(self):
        item = {"id": "abc123", "cost": "v", "fuel_type": "v", "quantity_liters": "v", "vehicle_id": "v"}
        result = format_fuel_record(item, verbose=True)
        assert len(result) > 0


class TestTable:
    def test_basic_table(self):
        items = [{"id": "1", "cost": "v0", "fuel_type": "v1", "quantity_liters": "v2", "vehicle_id": "v3"}]
        result = format_fuel_record_table(items)
        assert "v0" in result

    def test_empty(self):
        result = format_fuel_record_table([])
        assert "No" in result


class TestSummary:
    def test_with_data(self):
        items = [
            {"fuel_type": "cat_a", "quantity_liters": 10},
            {"fuel_type": "cat_a", "quantity_liters": 20},
            {"fuel_type": "cat_b", "quantity_liters": 30},
        ]
        result = format_fuel_record_summary(items)
        assert "Total records: 3" in result

    def test_empty(self):
        result = format_fuel_record_summary([])
        assert "No data" in result


class TestCsv:
    def test_basic_csv(self):
        items = [{"id": "1", "cost": "val"}]
        result = fuel_record_to_csv(items)
        assert "val" in result

    def test_empty(self):
        result = fuel_record_to_csv([])
        assert result == ""


class TestJsonReport:
    def test_with_meta(self):
        items = [{"id": "1"}]
        result = fuel_record_to_json_report(items)
        assert "generated_at" in result

    def test_without_meta(self):
        result = fuel_record_to_json_report([{"id": "1"}], include_meta=False)
        assert "generated_at" not in result


class TestCompact:
    def test_compact_format(self):
        item = {"id": "abcd1234xyz", "cost": "test", "record_status": "active"}
        result = format_fuel_record_compact(item)
        assert "abcd1234" in result


class TestDiff:
    def test_with_changes(self):
        result = format_fuel_record_diff({"name": "old"}, {"name": "new"})
        assert "Changes" in result

    def test_no_changes(self):
        item = {"name": "same"}
        result = format_fuel_record_diff(item, item)
        assert "No changes" in result


class TestStatusBadge:
    def test_known_status(self):
        assert format_status_badge("active") == "[ACTIVE]"

    def test_unknown_status(self):
        result = format_status_badge("custom")
        assert "CUSTOM" in result
