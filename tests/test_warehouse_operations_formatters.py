"""Tests for warehouse operations formatters."""

from fleet_ops.warehouse_operations_formatters import (
    format_status_badge,
    format_warehouse_record,
    format_warehouse_record_compact,
    format_warehouse_record_diff,
    format_warehouse_record_summary,
    format_warehouse_record_table,
    warehouse_record_to_csv,
    warehouse_record_to_json_report,
)


class TestFormatSingle:
    def test_basic_format(self):
        item = {"id": "abc123", "item_code": "test", "item_name": "val"}
        result = format_warehouse_record(item)
        assert "abc123" in result

    def test_verbose(self):
        item = {"id": "abc123", "item_code": "v", "item_name": "v", "quantity": "v", "warehouse_id": "v"}
        result = format_warehouse_record(item, verbose=True)
        assert len(result) > 0


class TestTable:
    def test_basic_table(self):
        items = [{"id": "1", "item_code": "v0", "item_name": "v1", "quantity": "v2", "warehouse_id": "v3"}]
        result = format_warehouse_record_table(items)
        assert "v0" in result

    def test_empty(self):
        result = format_warehouse_record_table([])
        assert "No" in result


class TestSummary:
    def test_with_data(self):
        items = [
            {"product_type": "cat_a", "stock_level": 10},
            {"product_type": "cat_a", "stock_level": 20},
            {"product_type": "cat_b", "stock_level": 30},
        ]
        result = format_warehouse_record_summary(items)
        assert "Total records: 3" in result

    def test_empty(self):
        result = format_warehouse_record_summary([])
        assert "No data" in result


class TestCsv:
    def test_basic_csv(self):
        items = [{"id": "1", "item_code": "val"}]
        result = warehouse_record_to_csv(items)
        assert "val" in result

    def test_empty(self):
        result = warehouse_record_to_csv([])
        assert result == ""


class TestJsonReport:
    def test_with_meta(self):
        items = [{"id": "1"}]
        result = warehouse_record_to_json_report(items)
        assert "generated_at" in result

    def test_without_meta(self):
        result = warehouse_record_to_json_report([{"id": "1"}], include_meta=False)
        assert "generated_at" not in result


class TestCompact:
    def test_compact_format(self):
        item = {"id": "abcd1234xyz", "item_code": "test", "zone_status": "active"}
        result = format_warehouse_record_compact(item)
        assert "abcd1234" in result


class TestDiff:
    def test_with_changes(self):
        result = format_warehouse_record_diff({"name": "old"}, {"name": "new"})
        assert "Changes" in result

    def test_no_changes(self):
        item = {"name": "same"}
        result = format_warehouse_record_diff(item, item)
        assert "No changes" in result


class TestStatusBadge:
    def test_known_status(self):
        assert format_status_badge("active") == "[ACTIVE]"

    def test_unknown_status(self):
        result = format_status_badge("custom")
        assert "CUSTOM" in result
