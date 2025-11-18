"""Tests for accident reporting analytics."""

from fleet_ops.accident_reporting_analytics import (
    analyze_damage_estimate_trend,
    calculate_damage_estimate_statistics,
    compare_periods,
    damage_estimate_distribution,
    detect_damage_estimate_outliers,
    group_by_severity,
    severity_breakdown,
    top_accidents_by_damage_estimate,
)


class TestStatistics:
    def test_basic_stats(self):
        items = [{"damage_estimate": 10}, {"damage_estimate": 20}, {"damage_estimate": 30}]
        stats = calculate_damage_estimate_statistics(items)
        assert stats["count"] == 3
        assert stats["min"] == 10
        assert stats["max"] == 30
        assert stats["mean"] == 20.0

    def test_empty(self):
        stats = calculate_damage_estimate_statistics([])
        assert stats["count"] == 0


class TestGroupBy:
    def test_groups(self):
        items = [
            {"severity": "a", "id": "1"},
            {"severity": "a", "id": "2"},
            {"severity": "b", "id": "3"},
        ]
        groups = group_by_severity(items)
        assert len(groups["a"]) == 2
        assert len(groups["b"]) == 1


class TestBreakdown:
    def test_breakdown(self):
        items = [{"severity": "a"}, {"severity": "a"}, {"severity": "b"}]
        result = severity_breakdown(items)
        assert result[0]["count"] == 2


class TestTrend:
    def test_trend(self):
        items = [
            {"incident_date": "2024-01-15", "damage_estimate": 10},
            {"incident_date": "2024-01-20", "damage_estimate": 20},
            {"incident_date": "2024-02-10", "damage_estimate": 30},
        ]
        trend = analyze_damage_estimate_trend(items)
        assert len(trend) == 2
        assert trend[0]["period"] == "2024-01"


class TestTopN:
    def test_top(self):
        items = [{"damage_estimate": i, "id": str(i)} for i in range(20)]
        result = top_accidents_by_damage_estimate(items, n=5)
        assert len(result) == 5


class TestComparePeriods:
    def test_compare(self):
        items = [
            {"incident_date": "2024-01-15", "damage_estimate": 10},
            {"incident_date": "2024-02-15", "damage_estimate": 20},
        ]
        result = compare_periods(items, "2024-01", "2024-02")
        assert result["period_a"]["count"] == 1


class TestDistribution:
    def test_distribution(self):
        items = [{"damage_estimate": i * 10} for i in range(10)]
        result = damage_estimate_distribution(items, buckets=3)
        assert len(result) == 3

    def test_empty(self):
        result = damage_estimate_distribution([])
        assert result == []


class TestOutliers:
    def test_detect(self):
        items = [{"damage_estimate": 10} for _ in range(20)]
        items.append({"damage_estimate": 1000})
        outliers = detect_damage_estimate_outliers(items, std_multiplier=2.0)
        assert len(outliers) >= 1

    def test_too_few(self):
        items = [{"damage_estimate": 10}]
        outliers = detect_damage_estimate_outliers(items)
        assert outliers == []
