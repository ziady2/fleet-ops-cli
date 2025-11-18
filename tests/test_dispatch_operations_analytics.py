"""Tests for dispatch operations analytics."""

from fleet_ops.dispatch_operations_analytics import (
    analyze_estimated_duration_hours_trend,
    calculate_estimated_duration_hours_statistics,
    compare_periods,
    detect_estimated_duration_hours_outliers,
    estimated_duration_hours_distribution,
    group_by_priority,
    priority_breakdown,
    top_dispatches_by_estimated_duration_hours,
)


class TestStatistics:
    def test_basic_stats(self):
        items = [{"estimated_duration_hours": 10}, {"estimated_duration_hours": 20}, {"estimated_duration_hours": 30}]
        stats = calculate_estimated_duration_hours_statistics(items)
        assert stats["count"] == 3
        assert stats["min"] == 10
        assert stats["max"] == 30
        assert stats["mean"] == 20.0

    def test_empty(self):
        stats = calculate_estimated_duration_hours_statistics([])
        assert stats["count"] == 0


class TestGroupBy:
    def test_groups(self):
        items = [
            {"priority": "a", "id": "1"},
            {"priority": "a", "id": "2"},
            {"priority": "b", "id": "3"},
        ]
        groups = group_by_priority(items)
        assert len(groups["a"]) == 2
        assert len(groups["b"]) == 1


class TestBreakdown:
    def test_breakdown(self):
        items = [{"priority": "a"}, {"priority": "a"}, {"priority": "b"}]
        result = priority_breakdown(items)
        assert result[0]["count"] == 2


class TestTrend:
    def test_trend(self):
        items = [
            {"dispatch_date": "2024-01-15", "estimated_duration_hours": 10},
            {"dispatch_date": "2024-01-20", "estimated_duration_hours": 20},
            {"dispatch_date": "2024-02-10", "estimated_duration_hours": 30},
        ]
        trend = analyze_estimated_duration_hours_trend(items)
        assert len(trend) == 2
        assert trend[0]["period"] == "2024-01"


class TestTopN:
    def test_top(self):
        items = [{"estimated_duration_hours": i, "id": str(i)} for i in range(20)]
        result = top_dispatches_by_estimated_duration_hours(items, n=5)
        assert len(result) == 5


class TestComparePeriods:
    def test_compare(self):
        items = [
            {"dispatch_date": "2024-01-15", "estimated_duration_hours": 10},
            {"dispatch_date": "2024-02-15", "estimated_duration_hours": 20},
        ]
        result = compare_periods(items, "2024-01", "2024-02")
        assert result["period_a"]["count"] == 1


class TestDistribution:
    def test_distribution(self):
        items = [{"estimated_duration_hours": i * 10} for i in range(10)]
        result = estimated_duration_hours_distribution(items, buckets=3)
        assert len(result) == 3

    def test_empty(self):
        result = estimated_duration_hours_distribution([])
        assert result == []


class TestOutliers:
    def test_detect(self):
        items = [{"estimated_duration_hours": 10} for _ in range(20)]
        items.append({"estimated_duration_hours": 1000})
        outliers = detect_estimated_duration_hours_outliers(items, std_multiplier=2.0)
        assert len(outliers) >= 1

    def test_too_few(self):
        items = [{"estimated_duration_hours": 10}]
        outliers = detect_estimated_duration_hours_outliers(items)
        assert outliers == []
