"""Tests for permit management formatters."""

from fleet_ops.permit_management_formatters import (
    format_permit,
    format_permit_compact,
    format_permit_diff,
    format_permit_summary,
    format_permit_table,
    format_status_badge,
    permit_to_csv,
    permit_to_json_report,
)


class TestFormatSingle:
    def test_basic_format(self):
        item = {"id": "abc123", "issue_date": "test", "permit_number": "val"}
        result = format_permit(item)
        assert "abc123" in result

    def test_verbose(self):
        item = {"id": "abc123", "issue_date": "v", "permit_number": "v", "permit_type": "v", "vehicle_id": "v"}
        result = format_permit(item, verbose=True)
        assert len(result) > 0


class TestTable:
    def test_basic_table(self):
        items = [{"id": "1", "issue_date": "v0", "permit_number": "v1", "permit_type": "v2", "vehicle_id": "v3"}]
        result = format_permit_table(items)
        assert "v0" in result

    def test_empty(self):
        result = format_permit_table([])
        assert "No" in result


class TestSummary:
    def test_with_data(self):
        items = [
            {"permit_type": "cat_a", "fee": 10},
            {"permit_type": "cat_a", "fee": 20},
            {"permit_type": "cat_b", "fee": 30},
        ]
        result = format_permit_summary(items)
        assert "Total records: 3" in result

    def test_empty(self):
        result = format_permit_summary([])
        assert "No data" in result


class TestCsv:
    def test_basic_csv(self):
        items = [{"id": "1", "issue_date": "val"}]
        result = permit_to_csv(items)
        assert "val" in result

    def test_empty(self):
        result = permit_to_csv([])
        assert result == ""


class TestJsonReport:
    def test_with_meta(self):
        items = [{"id": "1"}]
        result = permit_to_json_report(items)
        assert "generated_at" in result

    def test_without_meta(self):
        result = permit_to_json_report([{"id": "1"}], include_meta=False)
        assert "generated_at" not in result


class TestCompact:
    def test_compact_format(self):
        item = {"id": "abcd1234xyz", "issue_date": "test", "permit_status": "active"}
        result = format_permit_compact(item)
        assert "abcd1234" in result


class TestDiff:
    def test_with_changes(self):
        result = format_permit_diff({"name": "old"}, {"name": "new"})
        assert "Changes" in result

    def test_no_changes(self):
        item = {"name": "same"}
        result = format_permit_diff(item, item)
        assert "No changes" in result


class TestStatusBadge:
    def test_known_status(self):
        assert format_status_badge("active") == "[ACTIVE]"

    def test_unknown_status(self):
        result = format_status_badge("custom")
        assert "CUSTOM" in result
