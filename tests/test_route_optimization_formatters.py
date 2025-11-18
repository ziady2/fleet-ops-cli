"""Tests for route optimization formatters."""

from fleet_ops.route_optimization_formatters import (
    format_optimization,
    format_optimization_compact,
    format_optimization_diff,
    format_optimization_summary,
    format_optimization_table,
    format_status_badge,
    optimization_to_csv,
    optimization_to_json_report,
)


class TestFormatSingle:
    def test_basic_format(self):
        item = {"id": "abc123", "algorithm": "test", "optimized_distance_km": "val"}
        result = format_optimization(item)
        assert "abc123" in result

    def test_verbose(self):
        item = {
            "id": "abc123",
            "algorithm": "v",
            "optimized_distance_km": "v",
            "original_distance_km": "v",
            "route_id": "v",
        }
        result = format_optimization(item, verbose=True)
        assert len(result) > 0


class TestTable:
    def test_basic_table(self):
        items = [
            {
                "id": "1",
                "algorithm": "v0",
                "optimized_distance_km": "v1",
                "original_distance_km": "v2",
                "route_id": "v3",
            }
        ]
        result = format_optimization_table(items)
        assert "v0" in result

    def test_empty(self):
        result = format_optimization_table([])
        assert "No" in result


class TestSummary:
    def test_with_data(self):
        items = [
            {"algorithm": "cat_a", "distance_saved_km": 10},
            {"algorithm": "cat_a", "distance_saved_km": 20},
            {"algorithm": "cat_b", "distance_saved_km": 30},
        ]
        result = format_optimization_summary(items)
        assert "Total records: 3" in result

    def test_empty(self):
        result = format_optimization_summary([])
        assert "No data" in result


class TestCsv:
    def test_basic_csv(self):
        items = [{"id": "1", "algorithm": "val"}]
        result = optimization_to_csv(items)
        assert "val" in result

    def test_empty(self):
        result = optimization_to_csv([])
        assert result == ""


class TestJsonReport:
    def test_with_meta(self):
        items = [{"id": "1"}]
        result = optimization_to_json_report(items)
        assert "generated_at" in result

    def test_without_meta(self):
        result = optimization_to_json_report([{"id": "1"}], include_meta=False)
        assert "generated_at" not in result


class TestCompact:
    def test_compact_format(self):
        item = {"id": "abcd1234xyz", "algorithm": "test", "optimization_status": "active"}
        result = format_optimization_compact(item)
        assert "abcd1234" in result


class TestDiff:
    def test_with_changes(self):
        result = format_optimization_diff({"name": "old"}, {"name": "new"})
        assert "Changes" in result

    def test_no_changes(self):
        item = {"name": "same"}
        result = format_optimization_diff(item, item)
        assert "No changes" in result


class TestStatusBadge:
    def test_known_status(self):
        assert format_status_badge("active") == "[ACTIVE]"

    def test_unknown_status(self):
        result = format_status_badge("custom")
        assert "CUSTOM" in result
