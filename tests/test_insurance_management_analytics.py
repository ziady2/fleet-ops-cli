"""Tests for insurance management analytics."""

from fleet_ops.insurance_management_analytics import (
    analyze_premium_trend,
    calculate_premium_statistics,
    compare_periods,
    coverage_type_breakdown,
    detect_premium_outliers,
    group_by_coverage_type,
    premium_distribution,
    top_policies_by_premium,
)


class TestStatistics:
    def test_basic_stats(self):
        items = [{"premium": 10}, {"premium": 20}, {"premium": 30}]
        stats = calculate_premium_statistics(items)
        assert stats["count"] == 3
        assert stats["min"] == 10
        assert stats["max"] == 30
        assert stats["mean"] == 20.0

    def test_empty(self):
        stats = calculate_premium_statistics([])
        assert stats["count"] == 0


class TestGroupBy:
    def test_groups(self):
        items = [
            {"coverage_type": "a", "id": "1"},
            {"coverage_type": "a", "id": "2"},
            {"coverage_type": "b", "id": "3"},
        ]
        groups = group_by_coverage_type(items)
        assert len(groups["a"]) == 2
        assert len(groups["b"]) == 1


class TestBreakdown:
    def test_breakdown(self):
        items = [{"coverage_type": "a"}, {"coverage_type": "a"}, {"coverage_type": "b"}]
        result = coverage_type_breakdown(items)
        assert result[0]["count"] == 2


class TestTrend:
    def test_trend(self):
        items = [
            {"expiry_date": "2024-01-15", "premium": 10},
            {"expiry_date": "2024-01-20", "premium": 20},
            {"expiry_date": "2024-02-10", "premium": 30},
        ]
        trend = analyze_premium_trend(items)
        assert len(trend) == 2
        assert trend[0]["period"] == "2024-01"


class TestTopN:
    def test_top(self):
        items = [{"premium": i, "id": str(i)} for i in range(20)]
        result = top_policies_by_premium(items, n=5)
        assert len(result) == 5


class TestComparePeriods:
    def test_compare(self):
        items = [
            {"expiry_date": "2024-01-15", "premium": 10},
            {"expiry_date": "2024-02-15", "premium": 20},
        ]
        result = compare_periods(items, "2024-01", "2024-02")
        assert result["period_a"]["count"] == 1


class TestDistribution:
    def test_distribution(self):
        items = [{"premium": i * 10} for i in range(10)]
        result = premium_distribution(items, buckets=3)
        assert len(result) == 3

    def test_empty(self):
        result = premium_distribution([])
        assert result == []


class TestOutliers:
    def test_detect(self):
        items = [{"premium": 10} for _ in range(20)]
        items.append({"premium": 1000})
        outliers = detect_premium_outliers(items, std_multiplier=2.0)
        assert len(outliers) >= 1

    def test_too_few(self):
        items = [{"premium": 10}]
        outliers = detect_premium_outliers(items)
        assert outliers == []
