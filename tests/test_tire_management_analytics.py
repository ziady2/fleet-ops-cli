"""Tests for tire management analytics."""

from fleet_ops.tire_management_analytics import (
    analyze_tread_depth_mm_trend,
    calculate_tread_depth_mm_statistics,
    compare_periods,
    detect_tread_depth_mm_outliers,
    group_by_position,
    position_breakdown,
    top_tires_by_tread_depth_mm,
    tread_depth_mm_distribution,
)


class TestStatistics:
    def test_basic_stats(self):
        items = [{"tread_depth_mm": 10}, {"tread_depth_mm": 20}, {"tread_depth_mm": 30}]
        stats = calculate_tread_depth_mm_statistics(items)
        assert stats["count"] == 3
        assert stats["min"] == 10
        assert stats["max"] == 30
        assert stats["mean"] == 20.0

    def test_empty(self):
        stats = calculate_tread_depth_mm_statistics([])
        assert stats["count"] == 0


class TestGroupBy:
    def test_groups(self):
        items = [
            {"position": "a", "id": "1"},
            {"position": "a", "id": "2"},
            {"position": "b", "id": "3"},
        ]
        groups = group_by_position(items)
        assert len(groups["a"]) == 2
        assert len(groups["b"]) == 1


class TestBreakdown:
    def test_breakdown(self):
        items = [{"position": "a"}, {"position": "a"}, {"position": "b"}]
        result = position_breakdown(items)
        assert result[0]["count"] == 2


class TestTrend:
    def test_trend(self):
        items = [
            {"installed_date": "2024-01-15", "tread_depth_mm": 10},
            {"installed_date": "2024-01-20", "tread_depth_mm": 20},
            {"installed_date": "2024-02-10", "tread_depth_mm": 30},
        ]
        trend = analyze_tread_depth_mm_trend(items)
        assert len(trend) == 2
        assert trend[0]["period"] == "2024-01"


class TestTopN:
    def test_top(self):
        items = [{"tread_depth_mm": i, "id": str(i)} for i in range(20)]
        result = top_tires_by_tread_depth_mm(items, n=5)
        assert len(result) == 5


class TestComparePeriods:
    def test_compare(self):
        items = [
            {"installed_date": "2024-01-15", "tread_depth_mm": 10},
            {"installed_date": "2024-02-15", "tread_depth_mm": 20},
        ]
        result = compare_periods(items, "2024-01", "2024-02")
        assert result["period_a"]["count"] == 1


class TestDistribution:
    def test_distribution(self):
        items = [{"tread_depth_mm": i * 10} for i in range(10)]
        result = tread_depth_mm_distribution(items, buckets=3)
        assert len(result) == 3

    def test_empty(self):
        result = tread_depth_mm_distribution([])
        assert result == []


class TestOutliers:
    def test_detect(self):
        items = [{"tread_depth_mm": 10} for _ in range(20)]
        items.append({"tread_depth_mm": 1000})
        outliers = detect_tread_depth_mm_outliers(items, std_multiplier=2.0)
        assert len(outliers) >= 1

    def test_too_few(self):
        items = [{"tread_depth_mm": 10}]
        outliers = detect_tread_depth_mm_outliers(items)
        assert outliers == []
