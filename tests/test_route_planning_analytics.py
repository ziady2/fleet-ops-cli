"""Tests for route planning analytics."""

from fleet_ops.route_planning_analytics import (
    analyze_distance_km_trend,
    calculate_distance_km_statistics,
    compare_periods,
    detect_distance_km_outliers,
    distance_km_distribution,
    group_by_route_type,
    route_type_breakdown,
    top_routes_by_distance_km,
)


class TestStatistics:
    def test_basic_stats(self):
        items = [{"distance_km": 10}, {"distance_km": 20}, {"distance_km": 30}]
        stats = calculate_distance_km_statistics(items)
        assert stats["count"] == 3
        assert stats["min"] == 10
        assert stats["max"] == 30
        assert stats["mean"] == 20.0

    def test_empty(self):
        stats = calculate_distance_km_statistics([])
        assert stats["count"] == 0


class TestGroupBy:
    def test_groups(self):
        items = [
            {"route_type": "a", "id": "1"},
            {"route_type": "a", "id": "2"},
            {"route_type": "b", "id": "3"},
        ]
        groups = group_by_route_type(items)
        assert len(groups["a"]) == 2
        assert len(groups["b"]) == 1


class TestBreakdown:
    def test_breakdown(self):
        items = [{"route_type": "a"}, {"route_type": "a"}, {"route_type": "b"}]
        result = route_type_breakdown(items)
        assert result[0]["count"] == 2


class TestTrend:
    def test_trend(self):
        items = [
            {"planned_date": "2024-01-15", "distance_km": 10},
            {"planned_date": "2024-01-20", "distance_km": 20},
            {"planned_date": "2024-02-10", "distance_km": 30},
        ]
        trend = analyze_distance_km_trend(items)
        assert len(trend) == 2
        assert trend[0]["period"] == "2024-01"


class TestTopN:
    def test_top(self):
        items = [{"distance_km": i, "id": str(i)} for i in range(20)]
        result = top_routes_by_distance_km(items, n=5)
        assert len(result) == 5


class TestComparePeriods:
    def test_compare(self):
        items = [
            {"planned_date": "2024-01-15", "distance_km": 10},
            {"planned_date": "2024-02-15", "distance_km": 20},
        ]
        result = compare_periods(items, "2024-01", "2024-02")
        assert result["period_a"]["count"] == 1


class TestDistribution:
    def test_distribution(self):
        items = [{"distance_km": i * 10} for i in range(10)]
        result = distance_km_distribution(items, buckets=3)
        assert len(result) == 3

    def test_empty(self):
        result = distance_km_distribution([])
        assert result == []


class TestOutliers:
    def test_detect(self):
        items = [{"distance_km": 10} for _ in range(20)]
        items.append({"distance_km": 1000})
        outliers = detect_distance_km_outliers(items, std_multiplier=2.0)
        assert len(outliers) >= 1

    def test_too_few(self):
        items = [{"distance_km": 10}]
        outliers = detect_distance_km_outliers(items)
        assert outliers == []
