"""Tests for customs clearance formatters."""

from fleet_ops.customs_clearance_formatters import (
    customs_entry_to_csv,
    customs_entry_to_json_report,
    format_customs_entry,
    format_customs_entry_compact,
    format_customs_entry_diff,
    format_customs_entry_summary,
    format_customs_entry_table,
    format_status_badge,
)


class TestFormatSingle:
    def test_basic_format(self):
        item = {"id": "abc123", "cargo_id": "test", "declaration_number": "val"}
        result = format_customs_entry(item)
        assert "abc123" in result

    def test_verbose(self):
        item = {
            "id": "abc123",
            "cargo_id": "v",
            "declaration_number": "v",
            "destination_country": "v",
            "origin_country": "v",
        }
        result = format_customs_entry(item, verbose=True)
        assert len(result) > 0


class TestTable:
    def test_basic_table(self):
        items = [
            {
                "id": "1",
                "cargo_id": "v0",
                "declaration_number": "v1",
                "destination_country": "v2",
                "origin_country": "v3",
            }
        ]
        result = format_customs_entry_table(items)
        assert "v0" in result

    def test_empty(self):
        result = format_customs_entry_table([])
        assert "No" in result


class TestSummary:
    def test_with_data(self):
        items = [
            {"origin_country": "cat_a", "declared_value": 10},
            {"origin_country": "cat_a", "declared_value": 20},
            {"origin_country": "cat_b", "declared_value": 30},
        ]
        result = format_customs_entry_summary(items)
        assert "Total records: 3" in result

    def test_empty(self):
        result = format_customs_entry_summary([])
        assert "No data" in result


class TestCsv:
    def test_basic_csv(self):
        items = [{"id": "1", "cargo_id": "val"}]
        result = customs_entry_to_csv(items)
        assert "val" in result

    def test_empty(self):
        result = customs_entry_to_csv([])
        assert result == ""


class TestJsonReport:
    def test_with_meta(self):
        items = [{"id": "1"}]
        result = customs_entry_to_json_report(items)
        assert "generated_at" in result

    def test_without_meta(self):
        result = customs_entry_to_json_report([{"id": "1"}], include_meta=False)
        assert "generated_at" not in result


class TestCompact:
    def test_compact_format(self):
        item = {"id": "abcd1234xyz", "cargo_id": "test", "clearance_status": "active"}
        result = format_customs_entry_compact(item)
        assert "abcd1234" in result


class TestDiff:
    def test_with_changes(self):
        result = format_customs_entry_diff({"name": "old"}, {"name": "new"})
        assert "Changes" in result

    def test_no_changes(self):
        item = {"name": "same"}
        result = format_customs_entry_diff(item, item)
        assert "No changes" in result


class TestStatusBadge:
    def test_known_status(self):
        assert format_status_badge("active") == "[ACTIVE]"

    def test_unknown_status(self):
        result = format_status_badge("custom")
        assert "CUSTOM" in result
