"""Tests for analytics dashboard formatters."""

from fleet_ops.analytics_dashboard_formatters import (
    format_report,
    format_report_compact,
    format_report_diff,
    format_report_summary,
    format_report_table,
    format_status_badge,
    report_to_csv,
    report_to_json_report,
)


class TestFormatSingle:
    def test_basic_format(self):
        item = {"id": "abc123", "period_end": "test", "period_start": "val"}
        result = format_report(item)
        assert "abc123" in result

    def test_verbose(self):
        item = {"id": "abc123", "period_end": "v", "period_start": "v", "report_name": "v", "report_type": "v"}
        result = format_report(item, verbose=True)
        assert len(result) > 0


class TestTable:
    def test_basic_table(self):
        items = [{"id": "1", "period_end": "v0", "period_start": "v1", "report_name": "v2", "report_type": "v3"}]
        result = format_report_table(items)
        assert "v0" in result

    def test_empty(self):
        result = format_report_table([])
        assert "No" in result


class TestSummary:
    def test_with_data(self):
        items = [
            {"report_type": "cat_a", "metric_count": 10},
            {"report_type": "cat_a", "metric_count": 20},
            {"report_type": "cat_b", "metric_count": 30},
        ]
        result = format_report_summary(items)
        assert "Total records: 3" in result

    def test_empty(self):
        result = format_report_summary([])
        assert "No data" in result


class TestCsv:
    def test_basic_csv(self):
        items = [{"id": "1", "period_end": "val"}]
        result = report_to_csv(items)
        assert "val" in result

    def test_empty(self):
        result = report_to_csv([])
        assert result == ""


class TestJsonReport:
    def test_with_meta(self):
        items = [{"id": "1"}]
        result = report_to_json_report(items)
        assert "generated_at" in result

    def test_without_meta(self):
        result = report_to_json_report([{"id": "1"}], include_meta=False)
        assert "generated_at" not in result


class TestCompact:
    def test_compact_format(self):
        item = {"id": "abcd1234xyz", "period_end": "test", "report_status": "active"}
        result = format_report_compact(item)
        assert "abcd1234" in result


class TestDiff:
    def test_with_changes(self):
        result = format_report_diff({"name": "old"}, {"name": "new"})
        assert "Changes" in result

    def test_no_changes(self):
        item = {"name": "same"}
        result = format_report_diff(item, item)
        assert "No changes" in result


class TestStatusBadge:
    def test_known_status(self):
        assert format_status_badge("active") == "[ACTIVE]"

    def test_unknown_status(self):
        result = format_status_badge("custom")
        assert "CUSTOM" in result
