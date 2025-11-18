"""Tests for gps tracking analytics."""

from fleet_ops.gps_tracking_analytics import (
    analyze_speed_kmh_trend,
    calculate_speed_kmh_statistics,
    compare_periods,
    detect_speed_kmh_outliers,
    group_by_tracking_status,
    speed_kmh_distribution,
    top_GPS_records_by_speed_kmh,
    tracking_status_breakdown,
)


class TestStatistics:
    def test_basic_stats(self):
        items = [{"speed_kmh": 10}, {"speed_kmh": 20}, {"speed_kmh": 30}]
        stats = calculate_speed_kmh_statistics(items)
        assert stats["count"] == 3
        assert stats["min"] == 10
        assert stats["max"] == 30
        assert stats["mean"] == 20.0

    def test_empty(self):
        stats = calculate_speed_kmh_statistics([])
        assert stats["count"] == 0


class TestGroupBy:
    def test_groups(self):
        items = [
            {"tracking_status": "a", "id": "1"},
            {"tracking_status": "a", "id": "2"},
            {"tracking_status": "b", "id": "3"},
        ]
        groups = group_by_tracking_status(items)
        assert len(groups["a"]) == 2
        assert len(groups["b"]) == 1


class TestBreakdown:
    def test_breakdown(self):
        items = [{"tracking_status": "a"}, {"tracking_status": "a"}, {"tracking_status": "b"}]
        result = tracking_status_breakdown(items)
        assert result[0]["count"] == 2


class TestTrend:
    def test_trend(self):
        items = [
            {"recorded_at": "2024-01-15", "speed_kmh": 10},
            {"recorded_at": "2024-01-20", "speed_kmh": 20},
            {"recorded_at": "2024-02-10", "speed_kmh": 30},
        ]
        trend = analyze_speed_kmh_trend(items)
        assert len(trend) == 2
        assert trend[0]["period"] == "2024-01"


class TestTopN:
    def test_top(self):
        items = [{"speed_kmh": i, "id": str(i)} for i in range(20)]
        result = top_GPS_records_by_speed_kmh(items, n=5)
        assert len(result) == 5


class TestComparePeriods:
    def test_compare(self):
        items = [
            {"recorded_at": "2024-01-15", "speed_kmh": 10},
            {"recorded_at": "2024-02-15", "speed_kmh": 20},
        ]
        result = compare_periods(items, "2024-01", "2024-02")
        assert result["period_a"]["count"] == 1


class TestDistribution:
    def test_distribution(self):
        items = [{"speed_kmh": i * 10} for i in range(10)]
        result = speed_kmh_distribution(items, buckets=3)
        assert len(result) == 3

    def test_empty(self):
        result = speed_kmh_distribution([])
        assert result == []


class TestOutliers:
    def test_detect(self):
        items = [{"speed_kmh": 10} for _ in range(20)]
        items.append({"speed_kmh": 1000})
        outliers = detect_speed_kmh_outliers(items, std_multiplier=2.0)
        assert len(outliers) >= 1

    def test_too_few(self):
        items = [{"speed_kmh": 10}]
        outliers = detect_speed_kmh_outliers(items)
        assert outliers == []
