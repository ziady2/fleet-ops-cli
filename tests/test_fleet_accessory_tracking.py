"""Tests for fleet_accessory_tracking."""

import pytest

from fleet_ops.exceptions import NotFoundError, ValidationError
from fleet_ops.fleet_accessory_tracking import FleetAccessoryTrackingManager


class TestFleetAccessoryTracking:
    def test_create(self, tmp_storage, default_config):
        mgr = FleetAccessoryTrackingManager(tmp_storage, default_config)
        result = mgr.create(
            {
                "accessory_name": "GPS Unit",
                "category": "electronics",
                "serial_number": "GPS-12345",
                "assigned_vehicle_id": "VH-001",
            }
        )
        assert result["accessory_name"] == "GPS Unit"
        assert "id" in result
        assert "created_at" in result

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = FleetAccessoryTrackingManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"accessory_name": "X"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = FleetAccessoryTrackingManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "accessory_name": "GPS Unit",
                "category": "electronics",
                "serial_number": "GPS-12345",
                "assigned_vehicle_id": "VH-001",
            }
        )
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = FleetAccessoryTrackingManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "accessory_name": "GPS Unit",
                "category": "electronics",
                "serial_number": "GPS-12345",
                "assigned_vehicle_id": "VH-001",
            }
        )
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = FleetAccessoryTrackingManager(tmp_storage, default_config)
        bad_data = dict(
            {
                "accessory_name": "GPS Unit",
                "category": "electronics",
                "serial_number": "GPS-12345",
                "assigned_vehicle_id": "VH-001",
            }
        )
        bad_data["accessory_name"] = "X" * 300
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(bad_data)

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = FleetAccessoryTrackingManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = FleetAccessoryTrackingManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = FleetAccessoryTrackingManager(tmp_storage, default_config)
        mgr.create(
            {
                "accessory_name": "GPS Unit",
                "category": "electronics",
                "serial_number": "GPS-12345",
                "assigned_vehicle_id": "VH-001",
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_reassign_accessory_not_found(self, tmp_storage, default_config):
        mgr = FleetAccessoryTrackingManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.reassign_accessory("fake-id", "VH-002")
