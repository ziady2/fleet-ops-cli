"""Tests for permit management analytics."""

from fleet_ops.permit_management_analytics import (
    analyze_fee_trend,
    calculate_fee_statistics,
    compare_periods,
    detect_fee_outliers,
    fee_distribution,
    group_by_permit_type,
    permit_type_breakdown,
    top_permits_by_fee,
)


class TestStatistics:
    def test_basic_stats(self):
        items = [{"fee": 10}, {"fee": 20}, {"fee": 30}]
        stats = calculate_fee_statistics(items)
        assert stats["count"] == 3
        assert stats["min"] == 10
        assert stats["max"] == 30
        assert stats["mean"] == 20.0

    def test_empty(self):
        stats = calculate_fee_statistics([])
        assert stats["count"] == 0


class TestGroupBy:
    def test_groups(self):
        items = [
            {"permit_type": "a", "id": "1"},
            {"permit_type": "a", "id": "2"},
            {"permit_type": "b", "id": "3"},
        ]
        groups = group_by_permit_type(items)
        assert len(groups["a"]) == 2
        assert len(groups["b"]) == 1


class TestBreakdown:
    def test_breakdown(self):
        items = [{"permit_type": "a"}, {"permit_type": "a"}, {"permit_type": "b"}]
        result = permit_type_breakdown(items)
        assert result[0]["count"] == 2


class TestTrend:
    def test_trend(self):
        items = [
            {"expiry_date": "2024-01-15", "fee": 10},
            {"expiry_date": "2024-01-20", "fee": 20},
            {"expiry_date": "2024-02-10", "fee": 30},
        ]
        trend = analyze_fee_trend(items)
        assert len(trend) == 2
        assert trend[0]["period"] == "2024-01"


class TestTopN:
    def test_top(self):
        items = [{"fee": i, "id": str(i)} for i in range(20)]
        result = top_permits_by_fee(items, n=5)
        assert len(result) == 5


class TestComparePeriods:
    def test_compare(self):
        items = [
            {"expiry_date": "2024-01-15", "fee": 10},
            {"expiry_date": "2024-02-15", "fee": 20},
        ]
        result = compare_periods(items, "2024-01", "2024-02")
        assert result["period_a"]["count"] == 1


class TestDistribution:
    def test_distribution(self):
        items = [{"fee": i * 10} for i in range(10)]
        result = fee_distribution(items, buckets=3)
        assert len(result) == 3

    def test_empty(self):
        result = fee_distribution([])
        assert result == []


class TestOutliers:
    def test_detect(self):
        items = [{"fee": 10} for _ in range(20)]
        items.append({"fee": 1000})
        outliers = detect_fee_outliers(items, std_multiplier=2.0)
        assert len(outliers) >= 1

    def test_too_few(self):
        items = [{"fee": 10}]
        outliers = detect_fee_outliers(items)
        assert outliers == []
