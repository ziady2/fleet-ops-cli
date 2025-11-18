"""Tests for telematics analytics."""

from fleet_ops.telematics_analytics import (
    analyze_engine_rpm_trend,
    calculate_engine_rpm_statistics,
    compare_periods,
    detect_engine_rpm_outliers,
    device_status_breakdown,
    engine_rpm_distribution,
    group_by_device_status,
    top_telematics_records_by_engine_rpm,
)


class TestStatistics:
    def test_basic_stats(self):
        items = [{"engine_rpm": 10}, {"engine_rpm": 20}, {"engine_rpm": 30}]
        stats = calculate_engine_rpm_statistics(items)
        assert stats["count"] == 3
        assert stats["min"] == 10
        assert stats["max"] == 30
        assert stats["mean"] == 20.0

    def test_empty(self):
        stats = calculate_engine_rpm_statistics([])
        assert stats["count"] == 0


class TestGroupBy:
    def test_groups(self):
        items = [
            {"device_status": "a", "id": "1"},
            {"device_status": "a", "id": "2"},
            {"device_status": "b", "id": "3"},
        ]
        groups = group_by_device_status(items)
        assert len(groups["a"]) == 2
        assert len(groups["b"]) == 1


class TestBreakdown:
    def test_breakdown(self):
        items = [{"device_status": "a"}, {"device_status": "a"}, {"device_status": "b"}]
        result = device_status_breakdown(items)
        assert result[0]["count"] == 2


class TestTrend:
    def test_trend(self):
        items = [
            {"recorded_at": "2024-01-15", "engine_rpm": 10},
            {"recorded_at": "2024-01-20", "engine_rpm": 20},
            {"recorded_at": "2024-02-10", "engine_rpm": 30},
        ]
        trend = analyze_engine_rpm_trend(items)
        assert len(trend) == 2
        assert trend[0]["period"] == "2024-01"


class TestTopN:
    def test_top(self):
        items = [{"engine_rpm": i, "id": str(i)} for i in range(20)]
        result = top_telematics_records_by_engine_rpm(items, n=5)
        assert len(result) == 5


class TestComparePeriods:
    def test_compare(self):
        items = [
            {"recorded_at": "2024-01-15", "engine_rpm": 10},
            {"recorded_at": "2024-02-15", "engine_rpm": 20},
        ]
        result = compare_periods(items, "2024-01", "2024-02")
        assert result["period_a"]["count"] == 1


class TestDistribution:
    def test_distribution(self):
        items = [{"engine_rpm": i * 10} for i in range(10)]
        result = engine_rpm_distribution(items, buckets=3)
        assert len(result) == 3

    def test_empty(self):
        result = engine_rpm_distribution([])
        assert result == []


class TestOutliers:
    def test_detect(self):
        items = [{"engine_rpm": 10} for _ in range(20)]
        items.append({"engine_rpm": 1000})
        outliers = detect_engine_rpm_outliers(items, std_multiplier=2.0)
        assert len(outliers) >= 1

    def test_too_few(self):
        items = [{"engine_rpm": 10}]
        outliers = detect_engine_rpm_outliers(items)
        assert outliers == []
