"""Tests for fuel management analytics."""

from fleet_ops.fuel_management_analytics import (
    analyze_quantity_liters_trend,
    calculate_quantity_liters_statistics,
    compare_periods,
    detect_quantity_liters_outliers,
    fuel_type_breakdown,
    group_by_fuel_type,
    quantity_liters_distribution,
    top_fuel_records_by_quantity_liters,
)


class TestStatistics:
    def test_basic_stats(self):
        items = [{"quantity_liters": 10}, {"quantity_liters": 20}, {"quantity_liters": 30}]
        stats = calculate_quantity_liters_statistics(items)
        assert stats["count"] == 3
        assert stats["min"] == 10
        assert stats["max"] == 30
        assert stats["mean"] == 20.0

    def test_empty(self):
        stats = calculate_quantity_liters_statistics([])
        assert stats["count"] == 0


class TestGroupBy:
    def test_groups(self):
        items = [
            {"fuel_type": "a", "id": "1"},
            {"fuel_type": "a", "id": "2"},
            {"fuel_type": "b", "id": "3"},
        ]
        groups = group_by_fuel_type(items)
        assert len(groups["a"]) == 2
        assert len(groups["b"]) == 1


class TestBreakdown:
    def test_breakdown(self):
        items = [{"fuel_type": "a"}, {"fuel_type": "a"}, {"fuel_type": "b"}]
        result = fuel_type_breakdown(items)
        assert result[0]["count"] == 2


class TestTrend:
    def test_trend(self):
        items = [
            {"fill_date": "2024-01-15", "quantity_liters": 10},
            {"fill_date": "2024-01-20", "quantity_liters": 20},
            {"fill_date": "2024-02-10", "quantity_liters": 30},
        ]
        trend = analyze_quantity_liters_trend(items)
        assert len(trend) == 2
        assert trend[0]["period"] == "2024-01"


class TestTopN:
    def test_top(self):
        items = [{"quantity_liters": i, "id": str(i)} for i in range(20)]
        result = top_fuel_records_by_quantity_liters(items, n=5)
        assert len(result) == 5


class TestComparePeriods:
    def test_compare(self):
        items = [
            {"fill_date": "2024-01-15", "quantity_liters": 10},
            {"fill_date": "2024-02-15", "quantity_liters": 20},
        ]
        result = compare_periods(items, "2024-01", "2024-02")
        assert result["period_a"]["count"] == 1


class TestDistribution:
    def test_distribution(self):
        items = [{"quantity_liters": i * 10} for i in range(10)]
        result = quantity_liters_distribution(items, buckets=3)
        assert len(result) == 3

    def test_empty(self):
        result = quantity_liters_distribution([])
        assert result == []


class TestOutliers:
    def test_detect(self):
        items = [{"quantity_liters": 10} for _ in range(20)]
        items.append({"quantity_liters": 1000})
        outliers = detect_quantity_liters_outliers(items, std_multiplier=2.0)
        assert len(outliers) >= 1

    def test_too_few(self):
        items = [{"quantity_liters": 10}]
        outliers = detect_quantity_liters_outliers(items)
        assert outliers == []
