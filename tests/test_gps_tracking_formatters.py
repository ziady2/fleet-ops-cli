"""Tests for gps tracking formatters."""

from fleet_ops.gps_tracking_formatters import (
    format_gps_record,
    format_gps_record_compact,
    format_gps_record_diff,
    format_gps_record_summary,
    format_gps_record_table,
    format_status_badge,
    gps_record_to_csv,
    gps_record_to_json_report,
)


class TestFormatSingle:
    def test_basic_format(self):
        item = {"id": "abc123", "latitude": "test", "longitude": "val"}
        result = format_gps_record(item)
        assert "abc123" in result

    def test_verbose(self):
        item = {"id": "abc123", "latitude": "v", "longitude": "v", "timestamp": "v", "vehicle_id": "v"}
        result = format_gps_record(item, verbose=True)
        assert len(result) > 0


class TestTable:
    def test_basic_table(self):
        items = [{"id": "1", "latitude": "v0", "longitude": "v1", "timestamp": "v2", "vehicle_id": "v3"}]
        result = format_gps_record_table(items)
        assert "v0" in result

    def test_empty(self):
        result = format_gps_record_table([])
        assert "No" in result


class TestSummary:
    def test_with_data(self):
        items = [
            {"tracking_status": "cat_a", "speed_kmh": 10},
            {"tracking_status": "cat_a", "speed_kmh": 20},
            {"tracking_status": "cat_b", "speed_kmh": 30},
        ]
        result = format_gps_record_summary(items)
        assert "Total records: 3" in result

    def test_empty(self):
        result = format_gps_record_summary([])
        assert "No data" in result


class TestCsv:
    def test_basic_csv(self):
        items = [{"id": "1", "latitude": "val"}]
        result = gps_record_to_csv(items)
        assert "val" in result

    def test_empty(self):
        result = gps_record_to_csv([])
        assert result == ""


class TestJsonReport:
    def test_with_meta(self):
        items = [{"id": "1"}]
        result = gps_record_to_json_report(items)
        assert "generated_at" in result

    def test_without_meta(self):
        result = gps_record_to_json_report([{"id": "1"}], include_meta=False)
        assert "generated_at" not in result


class TestCompact:
    def test_compact_format(self):
        item = {"id": "abcd1234xyz", "latitude": "test", "tracking_status": "active"}
        result = format_gps_record_compact(item)
        assert "abcd1234" in result


class TestDiff:
    def test_with_changes(self):
        result = format_gps_record_diff({"name": "old"}, {"name": "new"})
        assert "Changes" in result

    def test_no_changes(self):
        item = {"name": "same"}
        result = format_gps_record_diff(item, item)
        assert "No changes" in result


class TestStatusBadge:
    def test_known_status(self):
        assert format_status_badge("active") == "[ACTIVE]"

    def test_unknown_status(self):
        result = format_status_badge("custom")
        assert "CUSTOM" in result
