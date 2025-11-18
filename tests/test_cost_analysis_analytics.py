"""Tests for cost analysis analytics."""

from fleet_ops.cost_analysis_analytics import (
    amount_distribution,
    analyze_amount_trend,
    calculate_amount_statistics,
    compare_periods,
    cost_category_breakdown,
    detect_amount_outliers,
    group_by_cost_category,
    top_cost_entries_by_amount,
)


class TestStatistics:
    def test_basic_stats(self):
        items = [{"amount": 10}, {"amount": 20}, {"amount": 30}]
        stats = calculate_amount_statistics(items)
        assert stats["count"] == 3
        assert stats["min"] == 10
        assert stats["max"] == 30
        assert stats["mean"] == 20.0

    def test_empty(self):
        stats = calculate_amount_statistics([])
        assert stats["count"] == 0


class TestGroupBy:
    def test_groups(self):
        items = [
            {"cost_category": "a", "id": "1"},
            {"cost_category": "a", "id": "2"},
            {"cost_category": "b", "id": "3"},
        ]
        groups = group_by_cost_category(items)
        assert len(groups["a"]) == 2
        assert len(groups["b"]) == 1


class TestBreakdown:
    def test_breakdown(self):
        items = [{"cost_category": "a"}, {"cost_category": "a"}, {"cost_category": "b"}]
        result = cost_category_breakdown(items)
        assert result[0]["count"] == 2


class TestTrend:
    def test_trend(self):
        items = [
            {"transaction_date": "2024-01-15", "amount": 10},
            {"transaction_date": "2024-01-20", "amount": 20},
            {"transaction_date": "2024-02-10", "amount": 30},
        ]
        trend = analyze_amount_trend(items)
        assert len(trend) == 2
        assert trend[0]["period"] == "2024-01"


class TestTopN:
    def test_top(self):
        items = [{"amount": i, "id": str(i)} for i in range(20)]
        result = top_cost_entries_by_amount(items, n=5)
        assert len(result) == 5


class TestComparePeriods:
    def test_compare(self):
        items = [
            {"transaction_date": "2024-01-15", "amount": 10},
            {"transaction_date": "2024-02-15", "amount": 20},
        ]
        result = compare_periods(items, "2024-01", "2024-02")
        assert result["period_a"]["count"] == 1


class TestDistribution:
    def test_distribution(self):
        items = [{"amount": i * 10} for i in range(10)]
        result = amount_distribution(items, buckets=3)
        assert len(result) == 3

    def test_empty(self):
        result = amount_distribution([])
        assert result == []


class TestOutliers:
    def test_detect(self):
        items = [{"amount": 10} for _ in range(20)]
        items.append({"amount": 1000})
        outliers = detect_amount_outliers(items, std_multiplier=2.0)
        assert len(outliers) >= 1

    def test_too_few(self):
        items = [{"amount": 10}]
        outliers = detect_amount_outliers(items)
        assert outliers == []
