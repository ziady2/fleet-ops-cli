"""Tests for performance metrics formatters."""

from fleet_ops.performance_metrics_formatters import (
    format_metric,
    format_metric_compact,
    format_metric_diff,
    format_metric_summary,
    format_metric_table,
    format_status_badge,
    metric_to_csv,
    metric_to_json_report,
)


class TestFormatSingle:
    def test_basic_format(self):
        item = {"id": "abc123", "entity_id": "test", "entity_type": "val"}
        result = format_metric(item)
        assert "abc123" in result

    def test_verbose(self):
        item = {"id": "abc123", "entity_id": "v", "entity_type": "v", "metric_name": "v", "metric_value": "v"}
        result = format_metric(item, verbose=True)
        assert len(result) > 0


class TestTable:
    def test_basic_table(self):
        items = [{"id": "1", "entity_id": "v0", "entity_type": "v1", "metric_name": "v2", "metric_value": "v3"}]
        result = format_metric_table(items)
        assert "v0" in result

    def test_empty(self):
        result = format_metric_table([])
        assert "No" in result


class TestSummary:
    def test_with_data(self):
        items = [
            {"entity_type": "cat_a", "metric_value": 10},
            {"entity_type": "cat_a", "metric_value": 20},
            {"entity_type": "cat_b", "metric_value": 30},
        ]
        result = format_metric_summary(items)
        assert "Total records: 3" in result

    def test_empty(self):
        result = format_metric_summary([])
        assert "No data" in result


class TestCsv:
    def test_basic_csv(self):
        items = [{"id": "1", "entity_id": "val"}]
        result = metric_to_csv(items)
        assert "val" in result

    def test_empty(self):
        result = metric_to_csv([])
        assert result == ""


class TestJsonReport:
    def test_with_meta(self):
        items = [{"id": "1"}]
        result = metric_to_json_report(items)
        assert "generated_at" in result

    def test_without_meta(self):
        result = metric_to_json_report([{"id": "1"}], include_meta=False)
        assert "generated_at" not in result


class TestCompact:
    def test_compact_format(self):
        item = {"id": "abcd1234xyz", "entity_id": "test", "evaluation_status": "active"}
        result = format_metric_compact(item)
        assert "abcd1234" in result


class TestDiff:
    def test_with_changes(self):
        result = format_metric_diff({"name": "old"}, {"name": "new"})
        assert "Changes" in result

    def test_no_changes(self):
        item = {"name": "same"}
        result = format_metric_diff(item, item)
        assert "No changes" in result


class TestStatusBadge:
    def test_known_status(self):
        assert format_status_badge("active") == "[ACTIVE]"

    def test_unknown_status(self):
        result = format_status_badge("custom")
        assert "CUSTOM" in result
