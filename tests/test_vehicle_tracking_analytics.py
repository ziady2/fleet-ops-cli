"""Tests for vehicle tracking analytics."""

from fleet_ops.vehicle_tracking_analytics import (
    analyze_mileage_trend,
    calculate_mileage_statistics,
    compare_periods,
    detect_mileage_outliers,
    group_by_vehicle_type,
    mileage_distribution,
    top_vehicles_by_mileage,
    vehicle_type_breakdown,
)


class TestStatistics:
    def test_basic_stats(self):
        items = [{"mileage": 10}, {"mileage": 20}, {"mileage": 30}]
        stats = calculate_mileage_statistics(items)
        assert stats["count"] == 3
        assert stats["min"] == 10
        assert stats["max"] == 30
        assert stats["mean"] == 20.0

    def test_empty(self):
        stats = calculate_mileage_statistics([])
        assert stats["count"] == 0


class TestGroupBy:
    def test_groups(self):
        items = [
            {"vehicle_type": "a", "id": "1"},
            {"vehicle_type": "a", "id": "2"},
            {"vehicle_type": "b", "id": "3"},
        ]
        groups = group_by_vehicle_type(items)
        assert len(groups["a"]) == 2
        assert len(groups["b"]) == 1


class TestBreakdown:
    def test_breakdown(self):
        items = [{"vehicle_type": "a"}, {"vehicle_type": "a"}, {"vehicle_type": "b"}]
        result = vehicle_type_breakdown(items)
        assert result[0]["count"] == 2


class TestTrend:
    def test_trend(self):
        items = [
            {"registration_date": "2024-01-15", "mileage": 10},
            {"registration_date": "2024-01-20", "mileage": 20},
            {"registration_date": "2024-02-10", "mileage": 30},
        ]
        trend = analyze_mileage_trend(items)
        assert len(trend) == 2
        assert trend[0]["period"] == "2024-01"


class TestTopN:
    def test_top(self):
        items = [{"mileage": i, "id": str(i)} for i in range(20)]
        result = top_vehicles_by_mileage(items, n=5)
        assert len(result) == 5


class TestComparePeriods:
    def test_compare(self):
        items = [
            {"registration_date": "2024-01-15", "mileage": 10},
            {"registration_date": "2024-02-15", "mileage": 20},
        ]
        result = compare_periods(items, "2024-01", "2024-02")
        assert result["period_a"]["count"] == 1


class TestDistribution:
    def test_distribution(self):
        items = [{"mileage": i * 10} for i in range(10)]
        result = mileage_distribution(items, buckets=3)
        assert len(result) == 3

    def test_empty(self):
        result = mileage_distribution([])
        assert result == []


class TestOutliers:
    def test_detect(self):
        items = [{"mileage": 10} for _ in range(20)]
        items.append({"mileage": 1000})
        outliers = detect_mileage_outliers(items, std_multiplier=2.0)
        assert len(outliers) >= 1

    def test_too_few(self):
        items = [{"mileage": 10}]
        outliers = detect_mileage_outliers(items)
        assert outliers == []
