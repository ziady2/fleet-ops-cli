"""Tests for safety management formatters."""

from fleet_ops.safety_management_formatters import (
    format_safety_record,
    format_safety_record_compact,
    format_safety_record_diff,
    format_safety_record_summary,
    format_safety_record_table,
    format_status_badge,
    safety_record_to_csv,
    safety_record_to_json_report,
)


class TestFormatSingle:
    def test_basic_format(self):
        item = {"id": "abc123", "date": "test", "incident_type": "val"}
        result = format_safety_record(item)
        assert "abc123" in result

    def test_verbose(self):
        item = {"id": "abc123", "date": "v", "incident_type": "v", "location": "v", "severity": "v"}
        result = format_safety_record(item, verbose=True)
        assert len(result) > 0


class TestTable:
    def test_basic_table(self):
        items = [{"id": "1", "date": "v0", "incident_type": "v1", "location": "v2", "severity": "v3"}]
        result = format_safety_record_table(items)
        assert "v0" in result

    def test_empty(self):
        result = format_safety_record_table([])
        assert "No" in result


class TestSummary:
    def test_with_data(self):
        items = [
            {"incident_type": "cat_a", "affected_persons": 10},
            {"incident_type": "cat_a", "affected_persons": 20},
            {"incident_type": "cat_b", "affected_persons": 30},
        ]
        result = format_safety_record_summary(items)
        assert "Total records: 3" in result

    def test_empty(self):
        result = format_safety_record_summary([])
        assert "No data" in result


class TestCsv:
    def test_basic_csv(self):
        items = [{"id": "1", "date": "val"}]
        result = safety_record_to_csv(items)
        assert "val" in result

    def test_empty(self):
        result = safety_record_to_csv([])
        assert result == ""


class TestJsonReport:
    def test_with_meta(self):
        items = [{"id": "1"}]
        result = safety_record_to_json_report(items)
        assert "generated_at" in result

    def test_without_meta(self):
        result = safety_record_to_json_report([{"id": "1"}], include_meta=False)
        assert "generated_at" not in result


class TestCompact:
    def test_compact_format(self):
        item = {"id": "abcd1234xyz", "date": "test", "investigation_status": "active"}
        result = format_safety_record_compact(item)
        assert "abcd1234" in result


class TestDiff:
    def test_with_changes(self):
        result = format_safety_record_diff({"name": "old"}, {"name": "new"})
        assert "Changes" in result

    def test_no_changes(self):
        item = {"name": "same"}
        result = format_safety_record_diff(item, item)
        assert "No changes" in result


class TestStatusBadge:
    def test_known_status(self):
        assert format_status_badge("active") == "[ACTIVE]"

    def test_unknown_status(self):
        result = format_status_badge("custom")
        assert "CUSTOM" in result
