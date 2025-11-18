"""Tests for compliance monitoring analytics."""

from fleet_ops.compliance_monitoring_analytics import (
    analyze_score_trend,
    calculate_score_statistics,
    compare_periods,
    compliance_type_breakdown,
    detect_score_outliers,
    group_by_compliance_type,
    score_distribution,
    top_compliance_records_by_score,
)


class TestStatistics:
    def test_basic_stats(self):
        items = [{"score": 10}, {"score": 20}, {"score": 30}]
        stats = calculate_score_statistics(items)
        assert stats["count"] == 3
        assert stats["min"] == 10
        assert stats["max"] == 30
        assert stats["mean"] == 20.0

    def test_empty(self):
        stats = calculate_score_statistics([])
        assert stats["count"] == 0


class TestGroupBy:
    def test_groups(self):
        items = [
            {"compliance_type": "a", "id": "1"},
            {"compliance_type": "a", "id": "2"},
            {"compliance_type": "b", "id": "3"},
        ]
        groups = group_by_compliance_type(items)
        assert len(groups["a"]) == 2
        assert len(groups["b"]) == 1


class TestBreakdown:
    def test_breakdown(self):
        items = [{"compliance_type": "a"}, {"compliance_type": "a"}, {"compliance_type": "b"}]
        result = compliance_type_breakdown(items)
        assert result[0]["count"] == 2


class TestTrend:
    def test_trend(self):
        items = [
            {"expiry_date": "2024-01-15", "score": 10},
            {"expiry_date": "2024-01-20", "score": 20},
            {"expiry_date": "2024-02-10", "score": 30},
        ]
        trend = analyze_score_trend(items)
        assert len(trend) == 2
        assert trend[0]["period"] == "2024-01"


class TestTopN:
    def test_top(self):
        items = [{"score": i, "id": str(i)} for i in range(20)]
        result = top_compliance_records_by_score(items, n=5)
        assert len(result) == 5


class TestComparePeriods:
    def test_compare(self):
        items = [
            {"expiry_date": "2024-01-15", "score": 10},
            {"expiry_date": "2024-02-15", "score": 20},
        ]
        result = compare_periods(items, "2024-01", "2024-02")
        assert result["period_a"]["count"] == 1


class TestDistribution:
    def test_distribution(self):
        items = [{"score": i * 10} for i in range(10)]
        result = score_distribution(items, buckets=3)
        assert len(result) == 3

    def test_empty(self):
        result = score_distribution([])
        assert result == []


class TestOutliers:
    def test_detect(self):
        items = [{"score": 10} for _ in range(20)]
        items.append({"score": 1000})
        outliers = detect_score_outliers(items, std_multiplier=2.0)
        assert len(outliers) >= 1

    def test_too_few(self):
        items = [{"score": 10}]
        outliers = detect_score_outliers(items)
        assert outliers == []
