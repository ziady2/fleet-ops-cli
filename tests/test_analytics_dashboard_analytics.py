"""Tests for analytics dashboard analytics."""

from fleet_ops.analytics_dashboard_analytics import (
    analyze_metric_count_trend,
    calculate_metric_count_statistics,
    compare_periods,
    detect_metric_count_outliers,
    group_by_report_type,
    metric_count_distribution,
    report_type_breakdown,
    top_reports_by_metric_count,
)


class TestStatistics:
    def test_basic_stats(self):
        items = [{"metric_count": 10}, {"metric_count": 20}, {"metric_count": 30}]
        stats = calculate_metric_count_statistics(items)
        assert stats["count"] == 3
        assert stats["min"] == 10
        assert stats["max"] == 30
        assert stats["mean"] == 20.0

    def test_empty(self):
        stats = calculate_metric_count_statistics([])
        assert stats["count"] == 0


class TestGroupBy:
    def test_groups(self):
        items = [
            {"report_type": "a", "id": "1"},
            {"report_type": "a", "id": "2"},
            {"report_type": "b", "id": "3"},
        ]
        groups = group_by_report_type(items)
        assert len(groups["a"]) == 2
        assert len(groups["b"]) == 1


class TestBreakdown:
    def test_breakdown(self):
        items = [{"report_type": "a"}, {"report_type": "a"}, {"report_type": "b"}]
        result = report_type_breakdown(items)
        assert result[0]["count"] == 2


class TestTrend:
    def test_trend(self):
        items = [
            {"generated_at": "2024-01-15", "metric_count": 10},
            {"generated_at": "2024-01-20", "metric_count": 20},
            {"generated_at": "2024-02-10", "metric_count": 30},
        ]
        trend = analyze_metric_count_trend(items)
        assert len(trend) == 2
        assert trend[0]["period"] == "2024-01"


class TestTopN:
    def test_top(self):
        items = [{"metric_count": i, "id": str(i)} for i in range(20)]
        result = top_reports_by_metric_count(items, n=5)
        assert len(result) == 5


class TestComparePeriods:
    def test_compare(self):
        items = [
            {"generated_at": "2024-01-15", "metric_count": 10},
            {"generated_at": "2024-02-15", "metric_count": 20},
        ]
        result = compare_periods(items, "2024-01", "2024-02")
        assert result["period_a"]["count"] == 1


class TestDistribution:
    def test_distribution(self):
        items = [{"metric_count": i * 10} for i in range(10)]
        result = metric_count_distribution(items, buckets=3)
        assert len(result) == 3

    def test_empty(self):
        result = metric_count_distribution([])
        assert result == []


class TestOutliers:
    def test_detect(self):
        items = [{"metric_count": 10} for _ in range(20)]
        items.append({"metric_count": 1000})
        outliers = detect_metric_count_outliers(items, std_multiplier=2.0)
        assert len(outliers) >= 1

    def test_too_few(self):
        items = [{"metric_count": 10}]
        outliers = detect_metric_count_outliers(items)
        assert outliers == []
