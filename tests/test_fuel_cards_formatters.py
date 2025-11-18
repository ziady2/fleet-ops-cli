"""Tests for fuel cards formatters."""

from fleet_ops.fuel_cards_formatters import (
    format_fuel_card,
    format_fuel_card_compact,
    format_fuel_card_diff,
    format_fuel_card_summary,
    format_fuel_card_table,
    format_status_badge,
    fuel_card_to_csv,
    fuel_card_to_json_report,
)


class TestFormatSingle:
    def test_basic_format(self):
        item = {"id": "abc123", "card_number": "test", "driver_id": "val"}
        result = format_fuel_card(item)
        assert "abc123" in result

    def test_verbose(self):
        item = {"id": "abc123", "card_number": "v", "driver_id": "v", "provider": "v", "vehicle_id": "v"}
        result = format_fuel_card(item, verbose=True)
        assert len(result) > 0


class TestTable:
    def test_basic_table(self):
        items = [{"id": "1", "card_number": "v0", "driver_id": "v1", "provider": "v2", "vehicle_id": "v3"}]
        result = format_fuel_card_table(items)
        assert "v0" in result

    def test_empty(self):
        result = format_fuel_card_table([])
        assert "No" in result


class TestSummary:
    def test_with_data(self):
        items = [
            {"provider": "cat_a", "current_balance": 10},
            {"provider": "cat_a", "current_balance": 20},
            {"provider": "cat_b", "current_balance": 30},
        ]
        result = format_fuel_card_summary(items)
        assert "Total records: 3" in result

    def test_empty(self):
        result = format_fuel_card_summary([])
        assert "No data" in result


class TestCsv:
    def test_basic_csv(self):
        items = [{"id": "1", "card_number": "val"}]
        result = fuel_card_to_csv(items)
        assert "val" in result

    def test_empty(self):
        result = fuel_card_to_csv([])
        assert result == ""


class TestJsonReport:
    def test_with_meta(self):
        items = [{"id": "1"}]
        result = fuel_card_to_json_report(items)
        assert "generated_at" in result

    def test_without_meta(self):
        result = fuel_card_to_json_report([{"id": "1"}], include_meta=False)
        assert "generated_at" not in result


class TestCompact:
    def test_compact_format(self):
        item = {"id": "abcd1234xyz", "card_number": "test", "card_status": "active"}
        result = format_fuel_card_compact(item)
        assert "abcd1234" in result


class TestDiff:
    def test_with_changes(self):
        result = format_fuel_card_diff({"name": "old"}, {"name": "new"})
        assert "Changes" in result

    def test_no_changes(self):
        item = {"name": "same"}
        result = format_fuel_card_diff(item, item)
        assert "No changes" in result


class TestStatusBadge:
    def test_known_status(self):
        assert format_status_badge("active") == "[ACTIVE]"

    def test_unknown_status(self):
        result = format_status_badge("custom")
        assert "CUSTOM" in result
