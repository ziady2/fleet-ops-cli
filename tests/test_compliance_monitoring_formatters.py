"""Tests for compliance monitoring formatters."""

from fleet_ops.compliance_monitoring_formatters import (
    compliance_record_to_csv,
    compliance_record_to_json_report,
    format_compliance_record,
    format_compliance_record_compact,
    format_compliance_record_diff,
    format_compliance_record_summary,
    format_compliance_record_table,
    format_status_badge,
)


class TestFormatSingle:
    def test_basic_format(self):
        item = {"id": "abc123", "compliance_status": "test", "entity_id": "val"}
        result = format_compliance_record(item)
        assert "abc123" in result

    def test_verbose(self):
        item = {"id": "abc123", "compliance_status": "v", "entity_id": "v", "entity_type": "v", "regulation": "v"}
        result = format_compliance_record(item, verbose=True)
        assert len(result) > 0


class TestTable:
    def test_basic_table(self):
        items = [{"id": "1", "compliance_status": "v0", "entity_id": "v1", "entity_type": "v2", "regulation": "v3"}]
        result = format_compliance_record_table(items)
        assert "v0" in result

    def test_empty(self):
        result = format_compliance_record_table([])
        assert "No" in result


class TestSummary:
    def test_with_data(self):
        items = [
            {"compliance_type": "cat_a", "score": 10},
            {"compliance_type": "cat_a", "score": 20},
            {"compliance_type": "cat_b", "score": 30},
        ]
        result = format_compliance_record_summary(items)
        assert "Total records: 3" in result

    def test_empty(self):
        result = format_compliance_record_summary([])
        assert "No data" in result


class TestCsv:
    def test_basic_csv(self):
        items = [{"id": "1", "compliance_status": "val"}]
        result = compliance_record_to_csv(items)
        assert "val" in result

    def test_empty(self):
        result = compliance_record_to_csv([])
        assert result == ""


class TestJsonReport:
    def test_with_meta(self):
        items = [{"id": "1"}]
        result = compliance_record_to_json_report(items)
        assert "generated_at" in result

    def test_without_meta(self):
        result = compliance_record_to_json_report([{"id": "1"}], include_meta=False)
        assert "generated_at" not in result


class TestCompact:
    def test_compact_format(self):
        item = {"id": "abcd1234xyz", "compliance_status": "test"}
        result = format_compliance_record_compact(item)
        assert "abcd1234" in result


class TestDiff:
    def test_with_changes(self):
        result = format_compliance_record_diff({"name": "old"}, {"name": "new"})
        assert "Changes" in result

    def test_no_changes(self):
        item = {"name": "same"}
        result = format_compliance_record_diff(item, item)
        assert "No changes" in result


class TestStatusBadge:
    def test_known_status(self):
        assert format_status_badge("active") == "[ACTIVE]"

    def test_unknown_status(self):
        result = format_status_badge("custom")
        assert "CUSTOM" in result
