"""Tests for toll management formatters."""

from fleet_ops.toll_management_formatters import (
    format_status_badge,
    format_toll_record,
    format_toll_record_compact,
    format_toll_record_diff,
    format_toll_record_summary,
    format_toll_record_table,
    toll_record_to_csv,
    toll_record_to_json_report,
)


class TestFormatSingle:
    def test_basic_format(self):
        item = {"id": "abc123", "amount": "test", "date": "val"}
        result = format_toll_record(item)
        assert "abc123" in result

    def test_verbose(self):
        item = {"id": "abc123", "amount": "v", "date": "v", "toll_plaza": "v", "vehicle_id": "v"}
        result = format_toll_record(item, verbose=True)
        assert len(result) > 0


class TestTable:
    def test_basic_table(self):
        items = [{"id": "1", "amount": "v0", "date": "v1", "toll_plaza": "v2", "vehicle_id": "v3"}]
        result = format_toll_record_table(items)
        assert "v0" in result

    def test_empty(self):
        result = format_toll_record_table([])
        assert "No" in result


class TestSummary:
    def test_with_data(self):
        items = [
            {"payment_method": "cat_a", "toll_amount": 10},
            {"payment_method": "cat_a", "toll_amount": 20},
            {"payment_method": "cat_b", "toll_amount": 30},
        ]
        result = format_toll_record_summary(items)
        assert "Total records: 3" in result

    def test_empty(self):
        result = format_toll_record_summary([])
        assert "No data" in result


class TestCsv:
    def test_basic_csv(self):
        items = [{"id": "1", "amount": "val"}]
        result = toll_record_to_csv(items)
        assert "val" in result

    def test_empty(self):
        result = toll_record_to_csv([])
        assert result == ""


class TestJsonReport:
    def test_with_meta(self):
        items = [{"id": "1"}]
        result = toll_record_to_json_report(items)
        assert "generated_at" in result

    def test_without_meta(self):
        result = toll_record_to_json_report([{"id": "1"}], include_meta=False)
        assert "generated_at" not in result


class TestCompact:
    def test_compact_format(self):
        item = {"id": "abcd1234xyz", "amount": "test", "payment_status": "active"}
        result = format_toll_record_compact(item)
        assert "abcd1234" in result


class TestDiff:
    def test_with_changes(self):
        result = format_toll_record_diff({"name": "old"}, {"name": "new"})
        assert "Changes" in result

    def test_no_changes(self):
        item = {"name": "same"}
        result = format_toll_record_diff(item, item)
        assert "No changes" in result


class TestStatusBadge:
    def test_known_status(self):
        assert format_status_badge("active") == "[ACTIVE]"

    def test_unknown_status(self):
        result = format_status_badge("custom")
        assert "CUSTOM" in result
