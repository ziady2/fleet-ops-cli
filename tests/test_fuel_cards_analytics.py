"""Tests for fuel cards analytics."""

from fleet_ops.fuel_cards_analytics import (
    analyze_current_balance_trend,
    calculate_current_balance_statistics,
    compare_periods,
    current_balance_distribution,
    detect_current_balance_outliers,
    group_by_provider,
    provider_breakdown,
    top_fuel_cards_by_current_balance,
)


class TestStatistics:
    def test_basic_stats(self):
        items = [{"current_balance": 10}, {"current_balance": 20}, {"current_balance": 30}]
        stats = calculate_current_balance_statistics(items)
        assert stats["count"] == 3
        assert stats["min"] == 10
        assert stats["max"] == 30
        assert stats["mean"] == 20.0

    def test_empty(self):
        stats = calculate_current_balance_statistics([])
        assert stats["count"] == 0


class TestGroupBy:
    def test_groups(self):
        items = [
            {"provider": "a", "id": "1"},
            {"provider": "a", "id": "2"},
            {"provider": "b", "id": "3"},
        ]
        groups = group_by_provider(items)
        assert len(groups["a"]) == 2
        assert len(groups["b"]) == 1


class TestBreakdown:
    def test_breakdown(self):
        items = [{"provider": "a"}, {"provider": "a"}, {"provider": "b"}]
        result = provider_breakdown(items)
        assert result[0]["count"] == 2


class TestTrend:
    def test_trend(self):
        items = [
            {"expiry_date": "2024-01-15", "current_balance": 10},
            {"expiry_date": "2024-01-20", "current_balance": 20},
            {"expiry_date": "2024-02-10", "current_balance": 30},
        ]
        trend = analyze_current_balance_trend(items)
        assert len(trend) == 2
        assert trend[0]["period"] == "2024-01"


class TestTopN:
    def test_top(self):
        items = [{"current_balance": i, "id": str(i)} for i in range(20)]
        result = top_fuel_cards_by_current_balance(items, n=5)
        assert len(result) == 5


class TestComparePeriods:
    def test_compare(self):
        items = [
            {"expiry_date": "2024-01-15", "current_balance": 10},
            {"expiry_date": "2024-02-15", "current_balance": 20},
        ]
        result = compare_periods(items, "2024-01", "2024-02")
        assert result["period_a"]["count"] == 1


class TestDistribution:
    def test_distribution(self):
        items = [{"current_balance": i * 10} for i in range(10)]
        result = current_balance_distribution(items, buckets=3)
        assert len(result) == 3

    def test_empty(self):
        result = current_balance_distribution([])
        assert result == []


class TestOutliers:
    def test_detect(self):
        items = [{"current_balance": 10} for _ in range(20)]
        items.append({"current_balance": 1000})
        outliers = detect_current_balance_outliers(items, std_multiplier=2.0)
        assert len(outliers) >= 1

    def test_too_few(self):
        items = [{"current_balance": 10}]
        outliers = detect_current_balance_outliers(items)
        assert outliers == []
