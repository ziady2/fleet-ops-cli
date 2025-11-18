"""Tests for load management formatters."""

from fleet_ops.load_management_formatters import (
    format_load,
    format_load_compact,
    format_load_diff,
    format_load_summary,
    format_load_table,
    format_status_badge,
    load_to_csv,
    load_to_json_report,
)


class TestFormatSingle:
    def test_basic_format(self):
        item = {"id": "abc123", "cargo_type": "test", "load_number": "val"}
        result = format_load(item)
        assert "abc123" in result

    def test_verbose(self):
        item = {"id": "abc123", "cargo_type": "v", "load_number": "v", "vehicle_id": "v", "weight_kg": "v"}
        result = format_load(item, verbose=True)
        assert len(result) > 0


class TestTable:
    def test_basic_table(self):
        items = [{"id": "1", "cargo_type": "v0", "load_number": "v1", "vehicle_id": "v2", "weight_kg": "v3"}]
        result = format_load_table(items)
        assert "v0" in result

    def test_empty(self):
        result = format_load_table([])
        assert "No" in result


class TestSummary:
    def test_with_data(self):
        items = [
            {"cargo_type": "cat_a", "weight_kg": 10},
            {"cargo_type": "cat_a", "weight_kg": 20},
            {"cargo_type": "cat_b", "weight_kg": 30},
        ]
        result = format_load_summary(items)
        assert "Total records: 3" in result

    def test_empty(self):
        result = format_load_summary([])
        assert "No data" in result


class TestCsv:
    def test_basic_csv(self):
        items = [{"id": "1", "cargo_type": "val"}]
        result = load_to_csv(items)
        assert "val" in result

    def test_empty(self):
        result = load_to_csv([])
        assert result == ""


class TestJsonReport:
    def test_with_meta(self):
        items = [{"id": "1"}]
        result = load_to_json_report(items)
        assert "generated_at" in result

    def test_without_meta(self):
        result = load_to_json_report([{"id": "1"}], include_meta=False)
        assert "generated_at" not in result


class TestCompact:
    def test_compact_format(self):
        item = {"id": "abcd1234xyz", "cargo_type": "test", "load_status": "active"}
        result = format_load_compact(item)
        assert "abcd1234" in result


class TestDiff:
    def test_with_changes(self):
        result = format_load_diff({"name": "old"}, {"name": "new"})
        assert "Changes" in result

    def test_no_changes(self):
        item = {"name": "same"}
        result = format_load_diff(item, item)
        assert "No changes" in result


class TestStatusBadge:
    def test_known_status(self):
        assert format_status_badge("active") == "[ACTIVE]"

    def test_unknown_status(self):
        result = format_status_badge("custom")
        assert "CUSTOM" in result
