"""Tests for safety management analytics."""

from fleet_ops.safety_management_analytics import (
    affected_persons_distribution,
    analyze_affected_persons_trend,
    calculate_affected_persons_statistics,
    compare_periods,
    detect_affected_persons_outliers,
    group_by_incident_type,
    incident_type_breakdown,
    top_safety_records_by_affected_persons,
)


class TestStatistics:
    def test_basic_stats(self):
        items = [{"affected_persons": 10}, {"affected_persons": 20}, {"affected_persons": 30}]
        stats = calculate_affected_persons_statistics(items)
        assert stats["count"] == 3
        assert stats["min"] == 10
        assert stats["max"] == 30
        assert stats["mean"] == 20.0

    def test_empty(self):
        stats = calculate_affected_persons_statistics([])
        assert stats["count"] == 0


class TestGroupBy:
    def test_groups(self):
        items = [
            {"incident_type": "a", "id": "1"},
            {"incident_type": "a", "id": "2"},
            {"incident_type": "b", "id": "3"},
        ]
        groups = group_by_incident_type(items)
        assert len(groups["a"]) == 2
        assert len(groups["b"]) == 1


class TestBreakdown:
    def test_breakdown(self):
        items = [{"incident_type": "a"}, {"incident_type": "a"}, {"incident_type": "b"}]
        result = incident_type_breakdown(items)
        assert result[0]["count"] == 2


class TestTrend:
    def test_trend(self):
        items = [
            {"incident_date": "2024-01-15", "affected_persons": 10},
            {"incident_date": "2024-01-20", "affected_persons": 20},
            {"incident_date": "2024-02-10", "affected_persons": 30},
        ]
        trend = analyze_affected_persons_trend(items)
        assert len(trend) == 2
        assert trend[0]["period"] == "2024-01"


class TestTopN:
    def test_top(self):
        items = [{"affected_persons": i, "id": str(i)} for i in range(20)]
        result = top_safety_records_by_affected_persons(items, n=5)
        assert len(result) == 5


class TestComparePeriods:
    def test_compare(self):
        items = [
            {"incident_date": "2024-01-15", "affected_persons": 10},
            {"incident_date": "2024-02-15", "affected_persons": 20},
        ]
        result = compare_periods(items, "2024-01", "2024-02")
        assert result["period_a"]["count"] == 1


class TestDistribution:
    def test_distribution(self):
        items = [{"affected_persons": i * 10} for i in range(10)]
        result = affected_persons_distribution(items, buckets=3)
        assert len(result) == 3

    def test_empty(self):
        result = affected_persons_distribution([])
        assert result == []


class TestOutliers:
    def test_detect(self):
        items = [{"affected_persons": 10} for _ in range(20)]
        items.append({"affected_persons": 1000})
        outliers = detect_affected_persons_outliers(items, std_multiplier=2.0)
        assert len(outliers) >= 1

    def test_too_few(self):
        items = [{"affected_persons": 10}]
        outliers = detect_affected_persons_outliers(items)
        assert outliers == []
