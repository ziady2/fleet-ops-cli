"""Tests for cargo management formatters."""

from fleet_ops.cargo_management_formatters import (
    cargo_to_csv,
    cargo_to_json_report,
    format_cargo,
    format_cargo_compact,
    format_cargo_diff,
    format_cargo_summary,
    format_cargo_table,
    format_status_badge,
)


class TestFormatSingle:
    def test_basic_format(self):
        item = {"id": "abc123", "cargo_id_code": "test", "classification": "val"}
        result = format_cargo(item)
        assert "abc123" in result

    def test_verbose(self):
        item = {"id": "abc123", "cargo_id_code": "v", "classification": "v", "description": "v", "weight_kg": "v"}
        result = format_cargo(item, verbose=True)
        assert len(result) > 0


class TestTable:
    def test_basic_table(self):
        items = [{"id": "1", "cargo_id_code": "v0", "classification": "v1", "description": "v2", "weight_kg": "v3"}]
        result = format_cargo_table(items)
        assert "v0" in result

    def test_empty(self):
        result = format_cargo_table([])
        assert "No" in result


class TestSummary:
    def test_with_data(self):
        items = [
            {"hazard_class": "cat_a", "weight_kg": 10},
            {"hazard_class": "cat_a", "weight_kg": 20},
            {"hazard_class": "cat_b", "weight_kg": 30},
        ]
        result = format_cargo_summary(items)
        assert "Total records: 3" in result

    def test_empty(self):
        result = format_cargo_summary([])
        assert "No data" in result


class TestCsv:
    def test_basic_csv(self):
        items = [{"id": "1", "cargo_id_code": "val"}]
        result = cargo_to_csv(items)
        assert "val" in result

    def test_empty(self):
        result = cargo_to_csv([])
        assert result == ""


class TestJsonReport:
    def test_with_meta(self):
        items = [{"id": "1"}]
        result = cargo_to_json_report(items)
        assert "generated_at" in result

    def test_without_meta(self):
        result = cargo_to_json_report([{"id": "1"}], include_meta=False)
        assert "generated_at" not in result


class TestCompact:
    def test_compact_format(self):
        item = {"id": "abcd1234xyz", "cargo_id_code": "test", "cargo_status": "active"}
        result = format_cargo_compact(item)
        assert "abcd1234" in result


class TestDiff:
    def test_with_changes(self):
        result = format_cargo_diff({"name": "old"}, {"name": "new"})
        assert "Changes" in result

    def test_no_changes(self):
        item = {"name": "same"}
        result = format_cargo_diff(item, item)
        assert "No changes" in result


class TestStatusBadge:
    def test_known_status(self):
        assert format_status_badge("active") == "[ACTIVE]"

    def test_unknown_status(self):
        result = format_status_badge("custom")
        assert "CUSTOM" in result
