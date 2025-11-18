"""Tests for gps tracking notifications."""

from fleet_ops.gps_tracking_notifications import (
    aggregate_alerts,
    build_gps_record_alert,
    check_expiring_GPS_records,
    check_missing_gps_record_data,
    check_speed_kmh_threshold,
    generate_gps_record_summary_notification,
)


class TestThreshold:
    def test_exceeds(self):
        items = [{"speed_kmh": 220, "id": "1"}]
        alerts = check_speed_kmh_threshold(items, threshold=120)
        assert len(alerts) == 1
        assert alerts[0]["exceeded_by"] > 0

    def test_below(self):
        items = [{"speed_kmh": 20, "id": "1"}]
        alerts = check_speed_kmh_threshold(items, threshold=120)
        assert len(alerts) == 0

    def test_critical_severity(self):
        items = [{"speed_kmh": 240, "id": "1"}]
        alerts = check_speed_kmh_threshold(items, threshold=120)
        assert alerts[0]["severity"] == "critical"


class TestExpiring:
    def test_expiring_items(self):
        from datetime import datetime, timedelta

        future = (datetime.utcnow() + timedelta(days=10)).isoformat()
        items = [{"recorded_at": future, "id": "1"}]
        result = check_expiring_GPS_records(items, days_ahead=30)
        assert len(result) == 1

    def test_no_expiring(self):
        items = [{"recorded_at": "2099-12-31", "id": "1"}]
        result = check_expiring_GPS_records(items, days_ahead=1)
        assert len(result) == 0


class TestBuildAlert:
    def test_build(self):
        item = {"id": "abc12345"}
        alert = build_gps_record_alert(item, "test_type", "Test message", "warning")
        assert alert["alert_type"] == "test_type"
        assert alert["severity"] == "warning"
        assert alert["acknowledged"] is False


class TestAggregateAlerts:
    def test_aggregate(self):
        alerts = [
            {"severity": "critical", "alert_type": "threshold"},
            {"severity": "warning", "alert_type": "threshold"},
            {"severity": "warning", "alert_type": "expiry"},
        ]
        result = aggregate_alerts(alerts)
        assert result["total"] == 3
        assert result["has_critical"] is True


class TestMissingData:
    def test_incomplete(self):
        items = [{"id": "1", "name": "test"}]
        result = check_missing_gps_record_data(items, ["name", "email", "phone"])
        assert len(result) == 1
        assert len(result[0]["missing_fields"]) == 2

    def test_complete(self):
        items = [{"id": "1", "name": "test", "email": "e", "phone": "p"}]
        result = check_missing_gps_record_data(items, ["name", "email", "phone"])
        assert len(result) == 0


class TestSummaryNotification:
    def test_summary(self):
        items = [{"speed_kmh": 10}, {"speed_kmh": 20}]
        result = generate_gps_record_summary_notification(items)
        assert result["total_count"] == 2
        assert result["avg_speed_kmh"] == 15.0

    def test_empty(self):
        result = generate_gps_record_summary_notification([])
        assert result["total_count"] == 0
