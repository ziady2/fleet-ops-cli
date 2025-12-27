import pytest

from fleet_ops.delivery_tracking import DeliveryTrackingManager
from fleet_ops.exceptions import (
    AuthenticationError,
    NotFoundError,
    ValidationError,
)


class TestDeliveryTracking:
    def test_create(self, tmp_storage, default_config):
        mgr = DeliveryTrackingManager(tmp_storage, default_config)
        d = mgr.create(
            {
                "tracking_number": "TRK-001",
                "recipient": "ACME Corp",
                "destination": "456 Oak Ave",
                "vehicle_id": "v-001",
            }
        )
        assert d["tracking_number"] == "TRK-001"
        assert "id" in d
        assert "created_at" in d

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = DeliveryTrackingManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"tracking_number": "X"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = DeliveryTrackingManager(tmp_storage, default_config)
        d = mgr.create(
            {
                "tracking_number": "TRK-001",
                "recipient": "ACME Corp",
                "destination": "456 Oak Ave",
                "vehicle_id": "v-001",
            }
        )
        with pytest.raises(ValueError, match="protected"):
            mgr.update(d["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = DeliveryTrackingManager(tmp_storage, default_config)
        d = mgr.create(
            {
                "tracking_number": "TRK-001",
                "recipient": "ACME Corp",
                "destination": "456 Oak Ave",
                "vehicle_id": "v-001",
            }
        )
        with pytest.raises(ValueError, match="Unknown"):
            mgr.update(d["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = DeliveryTrackingManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(
                {
                    "tracking_number": "X" * 150,
                    "recipient": "ACME Corp",
                    "destination": "456 Oak Ave",
                    "vehicle_id": "v-001",
                }
            )

    def test_confirm_delivery(self, tmp_storage, default_config):
        mgr = DeliveryTrackingManager(tmp_storage, default_config)
        d = mgr.create(
            {
                "tracking_number": "TRK-001",
                "recipient": "ACME Corp",
                "destination": "456 Oak Ave",
                "vehicle_id": "v-001",
            }
        )
        result = mgr.confirm_delivery(d["id"], "John Smith")
        assert result["signature"] == "John Smith"

    def test_confirm_delivery_not_found(self, tmp_storage, default_config):
        mgr = DeliveryTrackingManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.confirm_delivery("fake-id", "sig")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = DeliveryTrackingManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = DeliveryTrackingManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = DeliveryTrackingManager(tmp_storage, default_config)
        mgr.create(
            {
                "tracking_number": "TRK-001",
                "recipient": "ACME Corp",
                "destination": "456 Oak Ave",
                "vehicle_id": "v-001",
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_get(self, tmp_storage, default_config):
        mgr = DeliveryTrackingManager(tmp_storage, default_config)
        d = mgr.create(
            {
                "tracking_number": "TRK-001",
                "recipient": "ACME Corp",
                "destination": "456 Oak Ave",
                "vehicle_id": "v-001",
            }
        )
        found = mgr.get(d["id"])
        assert found is not None
        assert found["id"] == d["id"]

    def test_get_not_found(self, tmp_storage, default_config):
        mgr = DeliveryTrackingManager(tmp_storage, default_config)
        assert mgr.get("nonexistent") is None

    def test_delete(self, tmp_storage, default_config):
        mgr = DeliveryTrackingManager(tmp_storage, default_config)
        d = mgr.create(
            {
                "tracking_number": "TRK-001",
                "recipient": "ACME Corp",
                "destination": "456 Oak Ave",
                "vehicle_id": "v-001",
            }
        )
        assert mgr.delete(d["id"]) is True
        assert mgr.get(d["id"]) is None

    def test_access_denied(self, tmp_storage):
        mgr = DeliveryTrackingManager(tmp_storage, {})
        with pytest.raises(AuthenticationError):
            mgr.list_items()

    def test_list_items(self, tmp_storage, default_config):
        mgr = DeliveryTrackingManager(tmp_storage, default_config)
        mgr.create(
            {
                "tracking_number": "TRK-001",
                "recipient": "ACME Corp",
                "destination": "456 Oak Ave",
                "vehicle_id": "v-001",
            }
        )
        items = mgr.list_items()
        assert len(items) == 1
