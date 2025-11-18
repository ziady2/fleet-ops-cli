"""Tests for fleet inventory formatters."""

from fleet_ops.fleet_inventory_formatters import (
    format_inventory_item,
    format_inventory_item_compact,
    format_inventory_item_diff,
    format_inventory_item_summary,
    format_inventory_item_table,
    format_status_badge,
    inventory_item_to_csv,
    inventory_item_to_json_report,
)


class TestFormatSingle:
    def test_basic_format(self):
        item = {"id": "abc123", "acquisition_date": "test", "asset_tag": "val"}
        result = format_inventory_item(item)
        assert "abc123" in result

    def test_verbose(self):
        item = {"id": "abc123", "acquisition_date": "v", "asset_tag": "v", "asset_type": "v", "description": "v"}
        result = format_inventory_item(item, verbose=True)
        assert len(result) > 0


class TestTable:
    def test_basic_table(self):
        items = [{"id": "1", "acquisition_date": "v0", "asset_tag": "v1", "asset_type": "v2", "description": "v3"}]
        result = format_inventory_item_table(items)
        assert "v0" in result

    def test_empty(self):
        result = format_inventory_item_table([])
        assert "No" in result


class TestSummary:
    def test_with_data(self):
        items = [
            {"asset_type": "cat_a", "purchase_price": 10},
            {"asset_type": "cat_a", "purchase_price": 20},
            {"asset_type": "cat_b", "purchase_price": 30},
        ]
        result = format_inventory_item_summary(items)
        assert "Total records: 3" in result

    def test_empty(self):
        result = format_inventory_item_summary([])
        assert "No data" in result


class TestCsv:
    def test_basic_csv(self):
        items = [{"id": "1", "acquisition_date": "val"}]
        result = inventory_item_to_csv(items)
        assert "val" in result

    def test_empty(self):
        result = inventory_item_to_csv([])
        assert result == ""


class TestJsonReport:
    def test_with_meta(self):
        items = [{"id": "1"}]
        result = inventory_item_to_json_report(items)
        assert "generated_at" in result

    def test_without_meta(self):
        result = inventory_item_to_json_report([{"id": "1"}], include_meta=False)
        assert "generated_at" not in result


class TestCompact:
    def test_compact_format(self):
        item = {"id": "abcd1234xyz", "acquisition_date": "test", "asset_status": "active"}
        result = format_inventory_item_compact(item)
        assert "abcd1234" in result


class TestDiff:
    def test_with_changes(self):
        result = format_inventory_item_diff({"name": "old"}, {"name": "new"})
        assert "Changes" in result

    def test_no_changes(self):
        item = {"name": "same"}
        result = format_inventory_item_diff(item, item)
        assert "No changes" in result


class TestStatusBadge:
    def test_known_status(self):
        assert format_status_badge("active") == "[ACTIVE]"

    def test_unknown_status(self):
        result = format_status_badge("custom")
        assert "CUSTOM" in result
