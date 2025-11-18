"""Tests for customs clearance analytics."""

from fleet_ops.customs_clearance_analytics import (
    analyze_declared_value_trend,
    calculate_declared_value_statistics,
    compare_periods,
    declared_value_distribution,
    detect_declared_value_outliers,
    group_by_origin_country,
    origin_country_breakdown,
    top_customs_entries_by_declared_value,
)


class TestStatistics:
    def test_basic_stats(self):
        items = [{"declared_value": 10}, {"declared_value": 20}, {"declared_value": 30}]
        stats = calculate_declared_value_statistics(items)
        assert stats["count"] == 3
        assert stats["min"] == 10
        assert stats["max"] == 30
        assert stats["mean"] == 20.0

    def test_empty(self):
        stats = calculate_declared_value_statistics([])
        assert stats["count"] == 0


class TestGroupBy:
    def test_groups(self):
        items = [
            {"origin_country": "a", "id": "1"},
            {"origin_country": "a", "id": "2"},
            {"origin_country": "b", "id": "3"},
        ]
        groups = group_by_origin_country(items)
        assert len(groups["a"]) == 2
        assert len(groups["b"]) == 1


class TestBreakdown:
    def test_breakdown(self):
        items = [{"origin_country": "a"}, {"origin_country": "a"}, {"origin_country": "b"}]
        result = origin_country_breakdown(items)
        assert result[0]["count"] == 2


class TestTrend:
    def test_trend(self):
        items = [
            {"submission_date": "2024-01-15", "declared_value": 10},
            {"submission_date": "2024-01-20", "declared_value": 20},
            {"submission_date": "2024-02-10", "declared_value": 30},
        ]
        trend = analyze_declared_value_trend(items)
        assert len(trend) == 2
        assert trend[0]["period"] == "2024-01"


class TestTopN:
    def test_top(self):
        items = [{"declared_value": i, "id": str(i)} for i in range(20)]
        result = top_customs_entries_by_declared_value(items, n=5)
        assert len(result) == 5


class TestComparePeriods:
    def test_compare(self):
        items = [
            {"submission_date": "2024-01-15", "declared_value": 10},
            {"submission_date": "2024-02-15", "declared_value": 20},
        ]
        result = compare_periods(items, "2024-01", "2024-02")
        assert result["period_a"]["count"] == 1


class TestDistribution:
    def test_distribution(self):
        items = [{"declared_value": i * 10} for i in range(10)]
        result = declared_value_distribution(items, buckets=3)
        assert len(result) == 3

    def test_empty(self):
        result = declared_value_distribution([])
        assert result == []


class TestOutliers:
    def test_detect(self):
        items = [{"declared_value": 10} for _ in range(20)]
        items.append({"declared_value": 1000})
        outliers = detect_declared_value_outliers(items, std_multiplier=2.0)
        assert len(outliers) >= 1

    def test_too_few(self):
        items = [{"declared_value": 10}]
        outliers = detect_declared_value_outliers(items)
        assert outliers == []
