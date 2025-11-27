"""Tests for fleet notifications manager."""

import pytest

from fleet_ops.exceptions import NotFoundError, ValidationError
from fleet_ops.fleet_notifications import FleetNotificationsManager


class TestFleetNotifications:
    def test_create_notification(self, tmp_storage, default_config):
        mgr = FleetNotificationsManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "recipient_id": "driver-001",
                "notification_type": "delivery_alert",
                "message": "Package delayed",
            }
        )
        assert item["recipient_id"] == "driver-001"
        assert "id" in item
        assert "created_at" in item

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = FleetNotificationsManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"recipient_id": "X"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = FleetNotificationsManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "recipient_id": "r1",
                "notification_type": "alert",
                "message": "Test msg",
            }
        )
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = FleetNotificationsManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "recipient_id": "r1",
                "notification_type": "alert",
                "message": "Test msg",
            }
        )
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = FleetNotificationsManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(
                {
                    "recipient_id": "r1",
                    "notification_type": "alert",
                    "message": "X" * 3000,
                }
            )

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = FleetNotificationsManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = FleetNotificationsManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = FleetNotificationsManager(tmp_storage, default_config)
        mgr.create(
            {
                "recipient_id": "r1",
                "notification_type": "alert",
                "message": "Test msg",
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_mark_acknowledged_not_found(self, tmp_storage, default_config):
        mgr = FleetNotificationsManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.mark_acknowledged("fake-id")
