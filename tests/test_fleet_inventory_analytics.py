"""Tests for fleet inventory analytics."""

from fleet_ops.fleet_inventory_analytics import (
    analyze_purchase_price_trend,
    asset_type_breakdown,
    calculate_purchase_price_statistics,
    compare_periods,
    detect_purchase_price_outliers,
    group_by_asset_type,
    purchase_price_distribution,
    top_inventory_items_by_purchase_price,
)


class TestStatistics:
    def test_basic_stats(self):
        items = [{"purchase_price": 10}, {"purchase_price": 20}, {"purchase_price": 30}]
        stats = calculate_purchase_price_statistics(items)
        assert stats["count"] == 3
        assert stats["min"] == 10
        assert stats["max"] == 30
        assert stats["mean"] == 20.0

    def test_empty(self):
        stats = calculate_purchase_price_statistics([])
        assert stats["count"] == 0


class TestGroupBy:
    def test_groups(self):
        items = [
            {"asset_type": "a", "id": "1"},
            {"asset_type": "a", "id": "2"},
            {"asset_type": "b", "id": "3"},
        ]
        groups = group_by_asset_type(items)
        assert len(groups["a"]) == 2
        assert len(groups["b"]) == 1


class TestBreakdown:
    def test_breakdown(self):
        items = [{"asset_type": "a"}, {"asset_type": "a"}, {"asset_type": "b"}]
        result = asset_type_breakdown(items)
        assert result[0]["count"] == 2


class TestTrend:
    def test_trend(self):
        items = [
            {"purchase_date": "2024-01-15", "purchase_price": 10},
            {"purchase_date": "2024-01-20", "purchase_price": 20},
            {"purchase_date": "2024-02-10", "purchase_price": 30},
        ]
        trend = analyze_purchase_price_trend(items)
        assert len(trend) == 2
        assert trend[0]["period"] == "2024-01"


class TestTopN:
    def test_top(self):
        items = [{"purchase_price": i, "id": str(i)} for i in range(20)]
        result = top_inventory_items_by_purchase_price(items, n=5)
        assert len(result) == 5


class TestComparePeriods:
    def test_compare(self):
        items = [
            {"purchase_date": "2024-01-15", "purchase_price": 10},
            {"purchase_date": "2024-02-15", "purchase_price": 20},
        ]
        result = compare_periods(items, "2024-01", "2024-02")
        assert result["period_a"]["count"] == 1


class TestDistribution:
    def test_distribution(self):
        items = [{"purchase_price": i * 10} for i in range(10)]
        result = purchase_price_distribution(items, buckets=3)
        assert len(result) == 3

    def test_empty(self):
        result = purchase_price_distribution([])
        assert result == []


class TestOutliers:
    def test_detect(self):
        items = [{"purchase_price": 10} for _ in range(20)]
        items.append({"purchase_price": 1000})
        outliers = detect_purchase_price_outliers(items, std_multiplier=2.0)
        assert len(outliers) >= 1

    def test_too_few(self):
        items = [{"purchase_price": 10}]
        outliers = detect_purchase_price_outliers(items)
        assert outliers == []
