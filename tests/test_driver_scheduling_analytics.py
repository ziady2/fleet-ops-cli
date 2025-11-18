"""Tests for driver scheduling analytics."""

from fleet_ops.driver_scheduling_analytics import (
    analyze_overtime_hours_trend,
    calculate_overtime_hours_statistics,
    compare_periods,
    detect_overtime_hours_outliers,
    group_by_schedule_type,
    overtime_hours_distribution,
    schedule_type_breakdown,
    top_schedules_by_overtime_hours,
)


class TestStatistics:
    def test_basic_stats(self):
        items = [{"overtime_hours": 10}, {"overtime_hours": 20}, {"overtime_hours": 30}]
        stats = calculate_overtime_hours_statistics(items)
        assert stats["count"] == 3
        assert stats["min"] == 10
        assert stats["max"] == 30
        assert stats["mean"] == 20.0

    def test_empty(self):
        stats = calculate_overtime_hours_statistics([])
        assert stats["count"] == 0


class TestGroupBy:
    def test_groups(self):
        items = [
            {"schedule_type": "a", "id": "1"},
            {"schedule_type": "a", "id": "2"},
            {"schedule_type": "b", "id": "3"},
        ]
        groups = group_by_schedule_type(items)
        assert len(groups["a"]) == 2
        assert len(groups["b"]) == 1


class TestBreakdown:
    def test_breakdown(self):
        items = [{"schedule_type": "a"}, {"schedule_type": "a"}, {"schedule_type": "b"}]
        result = schedule_type_breakdown(items)
        assert result[0]["count"] == 2


class TestTrend:
    def test_trend(self):
        items = [
            {"shift_start": "2024-01-15", "overtime_hours": 10},
            {"shift_start": "2024-01-20", "overtime_hours": 20},
            {"shift_start": "2024-02-10", "overtime_hours": 30},
        ]
        trend = analyze_overtime_hours_trend(items)
        assert len(trend) == 2
        assert trend[0]["period"] == "2024-01"


class TestTopN:
    def test_top(self):
        items = [{"overtime_hours": i, "id": str(i)} for i in range(20)]
        result = top_schedules_by_overtime_hours(items, n=5)
        assert len(result) == 5


class TestComparePeriods:
    def test_compare(self):
        items = [
            {"shift_start": "2024-01-15", "overtime_hours": 10},
            {"shift_start": "2024-02-15", "overtime_hours": 20},
        ]
        result = compare_periods(items, "2024-01", "2024-02")
        assert result["period_a"]["count"] == 1


class TestDistribution:
    def test_distribution(self):
        items = [{"overtime_hours": i * 10} for i in range(10)]
        result = overtime_hours_distribution(items, buckets=3)
        assert len(result) == 3

    def test_empty(self):
        result = overtime_hours_distribution([])
        assert result == []


class TestOutliers:
    def test_detect(self):
        items = [{"overtime_hours": 10} for _ in range(20)]
        items.append({"overtime_hours": 1000})
        outliers = detect_overtime_hours_outliers(items, std_multiplier=2.0)
        assert len(outliers) >= 1

    def test_too_few(self):
        items = [{"overtime_hours": 10}]
        outliers = detect_overtime_hours_outliers(items)
        assert outliers == []
