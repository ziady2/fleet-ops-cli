"""Tests for driver management analytics."""

from fleet_ops.driver_management_analytics import (
    analyze_experience_years_trend,
    calculate_experience_years_statistics,
    compare_periods,
    detect_experience_years_outliers,
    experience_years_distribution,
    group_by_license_class,
    license_class_breakdown,
    top_drivers_by_experience_years,
)


class TestStatistics:
    def test_basic_stats(self):
        items = [{"experience_years": 10}, {"experience_years": 20}, {"experience_years": 30}]
        stats = calculate_experience_years_statistics(items)
        assert stats["count"] == 3
        assert stats["min"] == 10
        assert stats["max"] == 30
        assert stats["mean"] == 20.0

    def test_empty(self):
        stats = calculate_experience_years_statistics([])
        assert stats["count"] == 0


class TestGroupBy:
    def test_groups(self):
        items = [
            {"license_class": "a", "id": "1"},
            {"license_class": "a", "id": "2"},
            {"license_class": "b", "id": "3"},
        ]
        groups = group_by_license_class(items)
        assert len(groups["a"]) == 2
        assert len(groups["b"]) == 1


class TestBreakdown:
    def test_breakdown(self):
        items = [{"license_class": "a"}, {"license_class": "a"}, {"license_class": "b"}]
        result = license_class_breakdown(items)
        assert result[0]["count"] == 2


class TestTrend:
    def test_trend(self):
        items = [
            {"hire_date": "2024-01-15", "experience_years": 10},
            {"hire_date": "2024-01-20", "experience_years": 20},
            {"hire_date": "2024-02-10", "experience_years": 30},
        ]
        trend = analyze_experience_years_trend(items)
        assert len(trend) == 2
        assert trend[0]["period"] == "2024-01"


class TestTopN:
    def test_top(self):
        items = [{"experience_years": i, "id": str(i)} for i in range(20)]
        result = top_drivers_by_experience_years(items, n=5)
        assert len(result) == 5


class TestComparePeriods:
    def test_compare(self):
        items = [
            {"hire_date": "2024-01-15", "experience_years": 10},
            {"hire_date": "2024-02-15", "experience_years": 20},
        ]
        result = compare_periods(items, "2024-01", "2024-02")
        assert result["period_a"]["count"] == 1


class TestDistribution:
    def test_distribution(self):
        items = [{"experience_years": i * 10} for i in range(10)]
        result = experience_years_distribution(items, buckets=3)
        assert len(result) == 3

    def test_empty(self):
        result = experience_years_distribution([])
        assert result == []


class TestOutliers:
    def test_detect(self):
        items = [{"experience_years": 10} for _ in range(20)]
        items.append({"experience_years": 1000})
        outliers = detect_experience_years_outliers(items, std_multiplier=2.0)
        assert len(outliers) >= 1

    def test_too_few(self):
        items = [{"experience_years": 10}]
        outliers = detect_experience_years_outliers(items)
        assert outliers == []
