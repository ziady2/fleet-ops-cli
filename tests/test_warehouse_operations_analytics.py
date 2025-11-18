"""Tests for warehouse operations analytics."""

from fleet_ops.warehouse_operations_analytics import (
    analyze_stock_level_trend,
    calculate_stock_level_statistics,
    compare_periods,
    detect_stock_level_outliers,
    group_by_product_type,
    product_type_breakdown,
    stock_level_distribution,
    top_warehouse_records_by_stock_level,
)


class TestStatistics:
    def test_basic_stats(self):
        items = [{"stock_level": 10}, {"stock_level": 20}, {"stock_level": 30}]
        stats = calculate_stock_level_statistics(items)
        assert stats["count"] == 3
        assert stats["min"] == 10
        assert stats["max"] == 30
        assert stats["mean"] == 20.0

    def test_empty(self):
        stats = calculate_stock_level_statistics([])
        assert stats["count"] == 0


class TestGroupBy:
    def test_groups(self):
        items = [
            {"product_type": "a", "id": "1"},
            {"product_type": "a", "id": "2"},
            {"product_type": "b", "id": "3"},
        ]
        groups = group_by_product_type(items)
        assert len(groups["a"]) == 2
        assert len(groups["b"]) == 1


class TestBreakdown:
    def test_breakdown(self):
        items = [{"product_type": "a"}, {"product_type": "a"}, {"product_type": "b"}]
        result = product_type_breakdown(items)
        assert result[0]["count"] == 2


class TestTrend:
    def test_trend(self):
        items = [
            {"last_audit_date": "2024-01-15", "stock_level": 10},
            {"last_audit_date": "2024-01-20", "stock_level": 20},
            {"last_audit_date": "2024-02-10", "stock_level": 30},
        ]
        trend = analyze_stock_level_trend(items)
        assert len(trend) == 2
        assert trend[0]["period"] == "2024-01"


class TestTopN:
    def test_top(self):
        items = [{"stock_level": i, "id": str(i)} for i in range(20)]
        result = top_warehouse_records_by_stock_level(items, n=5)
        assert len(result) == 5


class TestComparePeriods:
    def test_compare(self):
        items = [
            {"last_audit_date": "2024-01-15", "stock_level": 10},
            {"last_audit_date": "2024-02-15", "stock_level": 20},
        ]
        result = compare_periods(items, "2024-01", "2024-02")
        assert result["period_a"]["count"] == 1


class TestDistribution:
    def test_distribution(self):
        items = [{"stock_level": i * 10} for i in range(10)]
        result = stock_level_distribution(items, buckets=3)
        assert len(result) == 3

    def test_empty(self):
        result = stock_level_distribution([])
        assert result == []


class TestOutliers:
    def test_detect(self):
        items = [{"stock_level": 10} for _ in range(20)]
        items.append({"stock_level": 1000})
        outliers = detect_stock_level_outliers(items, std_multiplier=2.0)
        assert len(outliers) >= 1

    def test_too_few(self):
        items = [{"stock_level": 10}]
        outliers = detect_stock_level_outliers(items)
        assert outliers == []
