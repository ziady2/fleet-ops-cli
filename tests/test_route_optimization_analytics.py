"""Tests for route optimization analytics."""

from fleet_ops.route_optimization_analytics import (
    algorithm_breakdown,
    analyze_distance_saved_km_trend,
    calculate_distance_saved_km_statistics,
    compare_periods,
    detect_distance_saved_km_outliers,
    distance_saved_km_distribution,
    group_by_algorithm,
    top_optimizations_by_distance_saved_km,
)


class TestStatistics:
    def test_basic_stats(self):
        items = [{"distance_saved_km": 10}, {"distance_saved_km": 20}, {"distance_saved_km": 30}]
        stats = calculate_distance_saved_km_statistics(items)
        assert stats["count"] == 3
        assert stats["min"] == 10
        assert stats["max"] == 30
        assert stats["mean"] == 20.0

    def test_empty(self):
        stats = calculate_distance_saved_km_statistics([])
        assert stats["count"] == 0


class TestGroupBy:
    def test_groups(self):
        items = [
            {"algorithm": "a", "id": "1"},
            {"algorithm": "a", "id": "2"},
            {"algorithm": "b", "id": "3"},
        ]
        groups = group_by_algorithm(items)
        assert len(groups["a"]) == 2
        assert len(groups["b"]) == 1


class TestBreakdown:
    def test_breakdown(self):
        items = [{"algorithm": "a"}, {"algorithm": "a"}, {"algorithm": "b"}]
        result = algorithm_breakdown(items)
        assert result[0]["count"] == 2


class TestTrend:
    def test_trend(self):
        items = [
            {"computed_at": "2024-01-15", "distance_saved_km": 10},
            {"computed_at": "2024-01-20", "distance_saved_km": 20},
            {"computed_at": "2024-02-10", "distance_saved_km": 30},
        ]
        trend = analyze_distance_saved_km_trend(items)
        assert len(trend) == 2
        assert trend[0]["period"] == "2024-01"


class TestTopN:
    def test_top(self):
        items = [{"distance_saved_km": i, "id": str(i)} for i in range(20)]
        result = top_optimizations_by_distance_saved_km(items, n=5)
        assert len(result) == 5


class TestComparePeriods:
    def test_compare(self):
        items = [
            {"computed_at": "2024-01-15", "distance_saved_km": 10},
            {"computed_at": "2024-02-15", "distance_saved_km": 20},
        ]
        result = compare_periods(items, "2024-01", "2024-02")
        assert result["period_a"]["count"] == 1


class TestDistribution:
    def test_distribution(self):
        items = [{"distance_saved_km": i * 10} for i in range(10)]
        result = distance_saved_km_distribution(items, buckets=3)
        assert len(result) == 3

    def test_empty(self):
        result = distance_saved_km_distribution([])
        assert result == []


class TestOutliers:
    def test_detect(self):
        items = [{"distance_saved_km": 10} for _ in range(20)]
        items.append({"distance_saved_km": 1000})
        outliers = detect_distance_saved_km_outliers(items, std_multiplier=2.0)
        assert len(outliers) >= 1

    def test_too_few(self):
        items = [{"distance_saved_km": 10}]
        outliers = detect_distance_saved_km_outliers(items)
        assert outliers == []
