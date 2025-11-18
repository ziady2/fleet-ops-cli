"""Tests for maintenance scheduling analytics."""

from fleet_ops.maintenance_scheduling_analytics import (
    analyze_cost_estimate_trend,
    calculate_cost_estimate_statistics,
    compare_periods,
    cost_estimate_distribution,
    detect_cost_estimate_outliers,
    group_by_maintenance_type,
    maintenance_type_breakdown,
    top_maintenance_records_by_cost_estimate,
)


class TestStatistics:
    def test_basic_stats(self):
        items = [{"cost_estimate": 10}, {"cost_estimate": 20}, {"cost_estimate": 30}]
        stats = calculate_cost_estimate_statistics(items)
        assert stats["count"] == 3
        assert stats["min"] == 10
        assert stats["max"] == 30
        assert stats["mean"] == 20.0

    def test_empty(self):
        stats = calculate_cost_estimate_statistics([])
        assert stats["count"] == 0


class TestGroupBy:
    def test_groups(self):
        items = [
            {"maintenance_type": "a", "id": "1"},
            {"maintenance_type": "a", "id": "2"},
            {"maintenance_type": "b", "id": "3"},
        ]
        groups = group_by_maintenance_type(items)
        assert len(groups["a"]) == 2
        assert len(groups["b"]) == 1


class TestBreakdown:
    def test_breakdown(self):
        items = [{"maintenance_type": "a"}, {"maintenance_type": "a"}, {"maintenance_type": "b"}]
        result = maintenance_type_breakdown(items)
        assert result[0]["count"] == 2


class TestTrend:
    def test_trend(self):
        items = [
            {"scheduled_date": "2024-01-15", "cost_estimate": 10},
            {"scheduled_date": "2024-01-20", "cost_estimate": 20},
            {"scheduled_date": "2024-02-10", "cost_estimate": 30},
        ]
        trend = analyze_cost_estimate_trend(items)
        assert len(trend) == 2
        assert trend[0]["period"] == "2024-01"


class TestTopN:
    def test_top(self):
        items = [{"cost_estimate": i, "id": str(i)} for i in range(20)]
        result = top_maintenance_records_by_cost_estimate(items, n=5)
        assert len(result) == 5


class TestComparePeriods:
    def test_compare(self):
        items = [
            {"scheduled_date": "2024-01-15", "cost_estimate": 10},
            {"scheduled_date": "2024-02-15", "cost_estimate": 20},
        ]
        result = compare_periods(items, "2024-01", "2024-02")
        assert result["period_a"]["count"] == 1


class TestDistribution:
    def test_distribution(self):
        items = [{"cost_estimate": i * 10} for i in range(10)]
        result = cost_estimate_distribution(items, buckets=3)
        assert len(result) == 3

    def test_empty(self):
        result = cost_estimate_distribution([])
        assert result == []


class TestOutliers:
    def test_detect(self):
        items = [{"cost_estimate": 10} for _ in range(20)]
        items.append({"cost_estimate": 1000})
        outliers = detect_cost_estimate_outliers(items, std_multiplier=2.0)
        assert len(outliers) >= 1

    def test_too_few(self):
        items = [{"cost_estimate": 10}]
        outliers = detect_cost_estimate_outliers(items)
        assert outliers == []
