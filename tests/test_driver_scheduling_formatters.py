"""Tests for driver scheduling formatters."""

from fleet_ops.driver_scheduling_formatters import (
    format_schedule,
    format_schedule_compact,
    format_schedule_diff,
    format_schedule_summary,
    format_schedule_table,
    format_status_badge,
    schedule_to_csv,
    schedule_to_json_report,
)


class TestFormatSingle:
    def test_basic_format(self):
        item = {"id": "abc123", "driver_id": "test", "schedule_type": "val"}
        result = format_schedule(item)
        assert "abc123" in result

    def test_verbose(self):
        item = {"id": "abc123", "driver_id": "v", "schedule_type": "v", "shift_end": "v", "shift_start": "v"}
        result = format_schedule(item, verbose=True)
        assert len(result) > 0


class TestTable:
    def test_basic_table(self):
        items = [{"id": "1", "driver_id": "v0", "schedule_type": "v1", "shift_end": "v2", "shift_start": "v3"}]
        result = format_schedule_table(items)
        assert "v0" in result

    def test_empty(self):
        result = format_schedule_table([])
        assert "No" in result


class TestSummary:
    def test_with_data(self):
        items = [
            {"schedule_type": "cat_a", "overtime_hours": 10},
            {"schedule_type": "cat_a", "overtime_hours": 20},
            {"schedule_type": "cat_b", "overtime_hours": 30},
        ]
        result = format_schedule_summary(items)
        assert "Total records: 3" in result

    def test_empty(self):
        result = format_schedule_summary([])
        assert "No data" in result


class TestCsv:
    def test_basic_csv(self):
        items = [{"id": "1", "driver_id": "val"}]
        result = schedule_to_csv(items)
        assert "val" in result

    def test_empty(self):
        result = schedule_to_csv([])
        assert result == ""


class TestJsonReport:
    def test_with_meta(self):
        items = [{"id": "1"}]
        result = schedule_to_json_report(items)
        assert "generated_at" in result

    def test_without_meta(self):
        result = schedule_to_json_report([{"id": "1"}], include_meta=False)
        assert "generated_at" not in result


class TestCompact:
    def test_compact_format(self):
        item = {"id": "abcd1234xyz", "driver_id": "test", "schedule_status": "active"}
        result = format_schedule_compact(item)
        assert "abcd1234" in result


class TestDiff:
    def test_with_changes(self):
        result = format_schedule_diff({"name": "old"}, {"name": "new"})
        assert "Changes" in result

    def test_no_changes(self):
        item = {"name": "same"}
        result = format_schedule_diff(item, item)
        assert "No changes" in result


class TestStatusBadge:
    def test_known_status(self):
        assert format_status_badge("active") == "[ACTIVE]"

    def test_unknown_status(self):
        result = format_status_badge("custom")
        assert "CUSTOM" in result
