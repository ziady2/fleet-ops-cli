"""Tests for freight billing analytics."""

from fleet_ops.freight_billing_analytics import (
    analyze_total_amount_trend,
    calculate_total_amount_statistics,
    compare_periods,
    detect_total_amount_outliers,
    group_by_payment_terms,
    payment_terms_breakdown,
    top_invoices_by_total_amount,
    total_amount_distribution,
)


class TestStatistics:
    def test_basic_stats(self):
        items = [{"total_amount": 10}, {"total_amount": 20}, {"total_amount": 30}]
        stats = calculate_total_amount_statistics(items)
        assert stats["count"] == 3
        assert stats["min"] == 10
        assert stats["max"] == 30
        assert stats["mean"] == 20.0

    def test_empty(self):
        stats = calculate_total_amount_statistics([])
        assert stats["count"] == 0


class TestGroupBy:
    def test_groups(self):
        items = [
            {"payment_terms": "a", "id": "1"},
            {"payment_terms": "a", "id": "2"},
            {"payment_terms": "b", "id": "3"},
        ]
        groups = group_by_payment_terms(items)
        assert len(groups["a"]) == 2
        assert len(groups["b"]) == 1


class TestBreakdown:
    def test_breakdown(self):
        items = [{"payment_terms": "a"}, {"payment_terms": "a"}, {"payment_terms": "b"}]
        result = payment_terms_breakdown(items)
        assert result[0]["count"] == 2


class TestTrend:
    def test_trend(self):
        items = [
            {"invoice_date": "2024-01-15", "total_amount": 10},
            {"invoice_date": "2024-01-20", "total_amount": 20},
            {"invoice_date": "2024-02-10", "total_amount": 30},
        ]
        trend = analyze_total_amount_trend(items)
        assert len(trend) == 2
        assert trend[0]["period"] == "2024-01"


class TestTopN:
    def test_top(self):
        items = [{"total_amount": i, "id": str(i)} for i in range(20)]
        result = top_invoices_by_total_amount(items, n=5)
        assert len(result) == 5


class TestComparePeriods:
    def test_compare(self):
        items = [
            {"invoice_date": "2024-01-15", "total_amount": 10},
            {"invoice_date": "2024-02-15", "total_amount": 20},
        ]
        result = compare_periods(items, "2024-01", "2024-02")
        assert result["period_a"]["count"] == 1


class TestDistribution:
    def test_distribution(self):
        items = [{"total_amount": i * 10} for i in range(10)]
        result = total_amount_distribution(items, buckets=3)
        assert len(result) == 3

    def test_empty(self):
        result = total_amount_distribution([])
        assert result == []


class TestOutliers:
    def test_detect(self):
        items = [{"total_amount": 10} for _ in range(20)]
        items.append({"total_amount": 1000})
        outliers = detect_total_amount_outliers(items, std_multiplier=2.0)
        assert len(outliers) >= 1

    def test_too_few(self):
        items = [{"total_amount": 10}]
        outliers = detect_total_amount_outliers(items)
        assert outliers == []
