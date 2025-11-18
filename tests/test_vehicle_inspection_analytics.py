"""Tests for vehicle inspection analytics."""

from fleet_ops.vehicle_inspection_analytics import (
    analyze_overall_score_trend,
    calculate_overall_score_statistics,
    compare_periods,
    detect_overall_score_outliers,
    group_by_inspection_type,
    inspection_type_breakdown,
    overall_score_distribution,
    top_inspections_by_overall_score,
)


class TestStatistics:
    def test_basic_stats(self):
        items = [{"overall_score": 10}, {"overall_score": 20}, {"overall_score": 30}]
        stats = calculate_overall_score_statistics(items)
        assert stats["count"] == 3
        assert stats["min"] == 10
        assert stats["max"] == 30
        assert stats["mean"] == 20.0

    def test_empty(self):
        stats = calculate_overall_score_statistics([])
        assert stats["count"] == 0


class TestGroupBy:
    def test_groups(self):
        items = [
            {"inspection_type": "a", "id": "1"},
            {"inspection_type": "a", "id": "2"},
            {"inspection_type": "b", "id": "3"},
        ]
        groups = group_by_inspection_type(items)
        assert len(groups["a"]) == 2
        assert len(groups["b"]) == 1


class TestBreakdown:
    def test_breakdown(self):
        items = [{"inspection_type": "a"}, {"inspection_type": "a"}, {"inspection_type": "b"}]
        result = inspection_type_breakdown(items)
        assert result[0]["count"] == 2


class TestTrend:
    def test_trend(self):
        items = [
            {"inspection_date": "2024-01-15", "overall_score": 10},
            {"inspection_date": "2024-01-20", "overall_score": 20},
            {"inspection_date": "2024-02-10", "overall_score": 30},
        ]
        trend = analyze_overall_score_trend(items)
        assert len(trend) == 2
        assert trend[0]["period"] == "2024-01"


class TestTopN:
    def test_top(self):
        items = [{"overall_score": i, "id": str(i)} for i in range(20)]
        result = top_inspections_by_overall_score(items, n=5)
        assert len(result) == 5


class TestComparePeriods:
    def test_compare(self):
        items = [
            {"inspection_date": "2024-01-15", "overall_score": 10},
            {"inspection_date": "2024-02-15", "overall_score": 20},
        ]
        result = compare_periods(items, "2024-01", "2024-02")
        assert result["period_a"]["count"] == 1


class TestDistribution:
    def test_distribution(self):
        items = [{"overall_score": i * 10} for i in range(10)]
        result = overall_score_distribution(items, buckets=3)
        assert len(result) == 3

    def test_empty(self):
        result = overall_score_distribution([])
        assert result == []


class TestOutliers:
    def test_detect(self):
        items = [{"overall_score": 10} for _ in range(20)]
        items.append({"overall_score": 1000})
        outliers = detect_overall_score_outliers(items, std_multiplier=2.0)
        assert len(outliers) >= 1

    def test_too_few(self):
        items = [{"overall_score": 10}]
        outliers = detect_overall_score_outliers(items)
        assert outliers == []
