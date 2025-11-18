"""Tests for vehicle inspection formatters."""

from fleet_ops.vehicle_inspection_formatters import (
    format_inspection,
    format_inspection_compact,
    format_inspection_diff,
    format_inspection_summary,
    format_inspection_table,
    format_status_badge,
    inspection_to_csv,
    inspection_to_json_report,
)


class TestFormatSingle:
    def test_basic_format(self):
        item = {"id": "abc123", "inspection_date": "test", "inspection_type": "val"}
        result = format_inspection(item)
        assert "abc123" in result

    def test_verbose(self):
        item = {"id": "abc123", "inspection_date": "v", "inspection_type": "v", "inspector": "v", "vehicle_id": "v"}
        result = format_inspection(item, verbose=True)
        assert len(result) > 0


class TestTable:
    def test_basic_table(self):
        items = [{"id": "1", "inspection_date": "v0", "inspection_type": "v1", "inspector": "v2", "vehicle_id": "v3"}]
        result = format_inspection_table(items)
        assert "v0" in result

    def test_empty(self):
        result = format_inspection_table([])
        assert "No" in result


class TestSummary:
    def test_with_data(self):
        items = [
            {"inspection_type": "cat_a", "overall_score": 10},
            {"inspection_type": "cat_a", "overall_score": 20},
            {"inspection_type": "cat_b", "overall_score": 30},
        ]
        result = format_inspection_summary(items)
        assert "Total records: 3" in result

    def test_empty(self):
        result = format_inspection_summary([])
        assert "No data" in result


class TestCsv:
    def test_basic_csv(self):
        items = [{"id": "1", "inspection_date": "val"}]
        result = inspection_to_csv(items)
        assert "val" in result

    def test_empty(self):
        result = inspection_to_csv([])
        assert result == ""


class TestJsonReport:
    def test_with_meta(self):
        items = [{"id": "1"}]
        result = inspection_to_json_report(items)
        assert "generated_at" in result

    def test_without_meta(self):
        result = inspection_to_json_report([{"id": "1"}], include_meta=False)
        assert "generated_at" not in result


class TestCompact:
    def test_compact_format(self):
        item = {"id": "abcd1234xyz", "inspection_date": "test", "inspection_status": "active"}
        result = format_inspection_compact(item)
        assert "abcd1234" in result


class TestDiff:
    def test_with_changes(self):
        result = format_inspection_diff({"name": "old"}, {"name": "new"})
        assert "Changes" in result

    def test_no_changes(self):
        item = {"name": "same"}
        result = format_inspection_diff(item, item)
        assert "No changes" in result


class TestStatusBadge:
    def test_known_status(self):
        assert format_status_badge("active") == "[ACTIVE]"

    def test_unknown_status(self):
        result = format_status_badge("custom")
        assert "CUSTOM" in result
