"""Tests for cargo management analytics."""

from fleet_ops.cargo_management_analytics import (
    analyze_weight_kg_trend,
    calculate_weight_kg_statistics,
    compare_periods,
    detect_weight_kg_outliers,
    group_by_hazard_class,
    hazard_class_breakdown,
    top_cargo_items_by_weight_kg,
    weight_kg_distribution,
)


class TestStatistics:
    def test_basic_stats(self):
        items = [{"weight_kg": 10}, {"weight_kg": 20}, {"weight_kg": 30}]
        stats = calculate_weight_kg_statistics(items)
        assert stats["count"] == 3
        assert stats["min"] == 10
        assert stats["max"] == 30
        assert stats["mean"] == 20.0

    def test_empty(self):
        stats = calculate_weight_kg_statistics([])
        assert stats["count"] == 0


class TestGroupBy:
    def test_groups(self):
        items = [
            {"hazard_class": "a", "id": "1"},
            {"hazard_class": "a", "id": "2"},
            {"hazard_class": "b", "id": "3"},
        ]
        groups = group_by_hazard_class(items)
        assert len(groups["a"]) == 2
        assert len(groups["b"]) == 1


class TestBreakdown:
    def test_breakdown(self):
        items = [{"hazard_class": "a"}, {"hazard_class": "a"}, {"hazard_class": "b"}]
        result = hazard_class_breakdown(items)
        assert result[0]["count"] == 2


class TestTrend:
    def test_trend(self):
        items = [
            {"received_date": "2024-01-15", "weight_kg": 10},
            {"received_date": "2024-01-20", "weight_kg": 20},
            {"received_date": "2024-02-10", "weight_kg": 30},
        ]
        trend = analyze_weight_kg_trend(items)
        assert len(trend) == 2
        assert trend[0]["period"] == "2024-01"


class TestTopN:
    def test_top(self):
        items = [{"weight_kg": i, "id": str(i)} for i in range(20)]
        result = top_cargo_items_by_weight_kg(items, n=5)
        assert len(result) == 5


class TestComparePeriods:
    def test_compare(self):
        items = [
            {"received_date": "2024-01-15", "weight_kg": 10},
            {"received_date": "2024-02-15", "weight_kg": 20},
        ]
        result = compare_periods(items, "2024-01", "2024-02")
        assert result["period_a"]["count"] == 1


class TestDistribution:
    def test_distribution(self):
        items = [{"weight_kg": i * 10} for i in range(10)]
        result = weight_kg_distribution(items, buckets=3)
        assert len(result) == 3

    def test_empty(self):
        result = weight_kg_distribution([])
        assert result == []


class TestOutliers:
    def test_detect(self):
        items = [{"weight_kg": 10} for _ in range(20)]
        items.append({"weight_kg": 1000})
        outliers = detect_weight_kg_outliers(items, std_multiplier=2.0)
        assert len(outliers) >= 1

    def test_too_few(self):
        items = [{"weight_kg": 10}]
        outliers = detect_weight_kg_outliers(items)
        assert outliers == []
