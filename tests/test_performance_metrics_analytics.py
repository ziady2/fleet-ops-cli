"""Tests for performance metrics analytics."""

from fleet_ops.performance_metrics_analytics import (
    analyze_metric_value_trend,
    calculate_metric_value_statistics,
    compare_periods,
    detect_metric_value_outliers,
    entity_type_breakdown,
    group_by_entity_type,
    metric_value_distribution,
    top_metrics_by_metric_value,
)


class TestStatistics:
    def test_basic_stats(self):
        items = [{"metric_value": 10}, {"metric_value": 20}, {"metric_value": 30}]
        stats = calculate_metric_value_statistics(items)
        assert stats["count"] == 3
        assert stats["min"] == 10
        assert stats["max"] == 30
        assert stats["mean"] == 20.0

    def test_empty(self):
        stats = calculate_metric_value_statistics([])
        assert stats["count"] == 0


class TestGroupBy:
    def test_groups(self):
        items = [
            {"entity_type": "a", "id": "1"},
            {"entity_type": "a", "id": "2"},
            {"entity_type": "b", "id": "3"},
        ]
        groups = group_by_entity_type(items)
        assert len(groups["a"]) == 2
        assert len(groups["b"]) == 1


class TestBreakdown:
    def test_breakdown(self):
        items = [{"entity_type": "a"}, {"entity_type": "a"}, {"entity_type": "b"}]
        result = entity_type_breakdown(items)
        assert result[0]["count"] == 2


class TestTrend:
    def test_trend(self):
        items = [
            {"measured_at": "2024-01-15", "metric_value": 10},
            {"measured_at": "2024-01-20", "metric_value": 20},
            {"measured_at": "2024-02-10", "metric_value": 30},
        ]
        trend = analyze_metric_value_trend(items)
        assert len(trend) == 2
        assert trend[0]["period"] == "2024-01"


class TestTopN:
    def test_top(self):
        items = [{"metric_value": i, "id": str(i)} for i in range(20)]
        result = top_metrics_by_metric_value(items, n=5)
        assert len(result) == 5


class TestComparePeriods:
    def test_compare(self):
        items = [
            {"measured_at": "2024-01-15", "metric_value": 10},
            {"measured_at": "2024-02-15", "metric_value": 20},
        ]
        result = compare_periods(items, "2024-01", "2024-02")
        assert result["period_a"]["count"] == 1


class TestDistribution:
    def test_distribution(self):
        items = [{"metric_value": i * 10} for i in range(10)]
        result = metric_value_distribution(items, buckets=3)
        assert len(result) == 3

    def test_empty(self):
        result = metric_value_distribution([])
        assert result == []


class TestOutliers:
    def test_detect(self):
        items = [{"metric_value": 10} for _ in range(20)]
        items.append({"metric_value": 1000})
        outliers = detect_metric_value_outliers(items, std_multiplier=2.0)
        assert len(outliers) >= 1

    def test_too_few(self):
        items = [{"metric_value": 10}]
        outliers = detect_metric_value_outliers(items)
        assert outliers == []
