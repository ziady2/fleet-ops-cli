"""Tests for vehicle tracking formatters."""

from fleet_ops.vehicle_tracking_formatters import (
    format_status_badge,
    format_vehicle,
    format_vehicle_compact,
    format_vehicle_diff,
    format_vehicle_summary,
    format_vehicle_table,
    vehicle_to_csv,
    vehicle_to_json_report,
)


class TestFormatSingle:
    def test_basic_format(self):
        item = {"id": "abc123", "make": "test", "model": "val"}
        result = format_vehicle(item)
        assert "abc123" in result

    def test_verbose(self):
        item = {"id": "abc123", "make": "v", "model": "v", "plate_number": "v", "vehicle_type": "v"}
        result = format_vehicle(item, verbose=True)
        assert len(result) > 0


class TestTable:
    def test_basic_table(self):
        items = [{"id": "1", "make": "v0", "model": "v1", "plate_number": "v2", "vehicle_type": "v3"}]
        result = format_vehicle_table(items)
        assert "v0" in result

    def test_empty(self):
        result = format_vehicle_table([])
        assert "No" in result


class TestSummary:
    def test_with_data(self):
        items = [
            {"vehicle_type": "cat_a", "mileage": 10},
            {"vehicle_type": "cat_a", "mileage": 20},
            {"vehicle_type": "cat_b", "mileage": 30},
        ]
        result = format_vehicle_summary(items)
        assert "Total records: 3" in result

    def test_empty(self):
        result = format_vehicle_summary([])
        assert "No data" in result


class TestCsv:
    def test_basic_csv(self):
        items = [{"id": "1", "make": "val"}]
        result = vehicle_to_csv(items)
        assert "val" in result

    def test_empty(self):
        result = vehicle_to_csv([])
        assert result == ""


class TestJsonReport:
    def test_with_meta(self):
        items = [{"id": "1"}]
        result = vehicle_to_json_report(items)
        assert "generated_at" in result

    def test_without_meta(self):
        result = vehicle_to_json_report([{"id": "1"}], include_meta=False)
        assert "generated_at" not in result


class TestCompact:
    def test_compact_format(self):
        item = {"id": "abcd1234xyz", "make": "test", "vehicle_status": "active"}
        result = format_vehicle_compact(item)
        assert "abcd1234" in result


class TestDiff:
    def test_with_changes(self):
        result = format_vehicle_diff({"name": "old"}, {"name": "new"})
        assert "Changes" in result

    def test_no_changes(self):
        item = {"name": "same"}
        result = format_vehicle_diff(item, item)
        assert "No changes" in result


class TestStatusBadge:
    def test_known_status(self):
        assert format_status_badge("active") == "[ACTIVE]"

    def test_unknown_status(self):
        result = format_status_badge("custom")
        assert "CUSTOM" in result
