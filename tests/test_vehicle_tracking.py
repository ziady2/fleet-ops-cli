import pytest

from fleet_ops.exceptions import (
    AuthenticationError,
    AuthorizationError,
    DuplicateError,
    NotFoundError,
    ValidationError,
)
from fleet_ops.vehicle_tracking import VehicleTrackingManager


class TestVehicleTracking:
    def test_create(self, tmp_storage, default_config):
        mgr = VehicleTrackingManager(tmp_storage, default_config)
        v = mgr.create(
            {
                "plate_number": "ABC-1234",
                "vehicle_type": "truck",
                "make": "Ford",
                "model": "F-150",
            }
        )
        assert v["plate_number"] == "ABC-1234"
        assert "id" in v
        assert "created_at" in v

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = VehicleTrackingManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"plate_number": "X"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = VehicleTrackingManager(tmp_storage, default_config)
        v = mgr.create(
            {
                "plate_number": "ABC-1234",
                "vehicle_type": "truck",
                "make": "Ford",
                "model": "F-150",
            }
        )
        with pytest.raises(ValueError, match="protected"):
            mgr.update(v["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = VehicleTrackingManager(tmp_storage, default_config)
        v = mgr.create(
            {
                "plate_number": "ABC-1234",
                "vehicle_type": "truck",
                "make": "Ford",
                "model": "F-150",
            }
        )
        with pytest.raises(ValueError, match="Unknown"):
            mgr.update(v["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = VehicleTrackingManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(
                {
                    "plate_number": "X" * 70,
                    "vehicle_type": "truck",
                    "make": "Ford",
                    "model": "F-150",
                }
            )

    def test_assign_driver(self, tmp_storage, default_config):
        mgr = VehicleTrackingManager(tmp_storage, default_config)
        v = mgr.create(
            {
                "plate_number": "ABC-1234",
                "vehicle_type": "truck",
                "make": "Ford",
                "model": "F-150",
            }
        )
        result = mgr.assign_driver(v["id"], "driver-123")
        assert result["assigned_driver"] == "driver-123"

    def test_assign_driver_not_found(self, tmp_storage, default_config):
        mgr = VehicleTrackingManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.assign_driver("fake-id", "driver-123")

    def test_update_mileage_validation(self, tmp_storage, default_config):
        mgr = VehicleTrackingManager(tmp_storage, default_config)
        v = mgr.create(
            {
                "plate_number": "ABC-1234",
                "vehicle_type": "truck",
                "make": "Ford",
                "model": "F-150",
            }
        )
        with pytest.raises(ValidationError, match="negative"):
            mgr.update_mileage(v["id"], -100)

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = VehicleTrackingManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = VehicleTrackingManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = VehicleTrackingManager(tmp_storage, default_config)
        mgr.create(
            {
                "plate_number": "ABC-1234",
                "vehicle_type": "truck",
                "make": "Ford",
                "model": "F-150",
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_get(self, tmp_storage, default_config):
        mgr = VehicleTrackingManager(tmp_storage, default_config)
        v = mgr.create(
            {
                "plate_number": "ABC-1234",
                "vehicle_type": "truck",
                "make": "Ford",
                "model": "F-150",
            }
        )
        found = mgr.get(v["id"])
        assert found is not None
        assert found["id"] == v["id"]

    def test_get_not_found(self, tmp_storage, default_config):
        mgr = VehicleTrackingManager(tmp_storage, default_config)
        assert mgr.get("nonexistent") is None

    def test_delete(self, tmp_storage, default_config):
        mgr = VehicleTrackingManager(tmp_storage, default_config)
        v = mgr.create(
            {
                "plate_number": "ABC-1234",
                "vehicle_type": "truck",
                "make": "Ford",
                "model": "F-150",
            }
        )
        assert mgr.delete(v["id"]) is True
        assert mgr.get(v["id"]) is None

    def test_access_denied(self, tmp_storage):
        mgr = VehicleTrackingManager(tmp_storage, {})
        with pytest.raises(AuthenticationError):
            mgr.list_items()

    def test_list_items(self, tmp_storage, default_config):
        mgr = VehicleTrackingManager(tmp_storage, default_config)
        mgr.create(
            {
                "plate_number": "ABC-1234",
                "vehicle_type": "truck",
                "make": "Ford",
                "model": "F-150",
            }
        )
        items = mgr.list_items()
        assert len(items) == 1

    def test_create_unique_duplicate(self, tmp_storage, default_config):
        mgr = VehicleTrackingManager(tmp_storage, default_config)
        mgr.create_unique(
            {
                "plate_number": "ABC-123",
                "vehicle_type": "truck",
                "make": "Ford",
                "model": "F-150",
            }
        )
        with pytest.raises(DuplicateError, match="already exists"):
            mgr.create_unique(
                {
                    "plate_number": "ABC-123",
                    "vehicle_type": "van",
                    "make": "Toyota",
                    "model": "HiAce",
                }
            )

    def test_decommission_viewer_blocked(self, tmp_storage):
        config = {
            "secret_key": "test-secret-key-12345",
            "api_key": "test-api-key-67890",
            "role": "viewer",
        }
        mgr = VehicleTrackingManager(tmp_storage, config)
        v = mgr.create(
            {
                "plate_number": "X",
                "vehicle_type": "car",
                "make": "A",
                "model": "B",
            }
        )
        with pytest.raises(AuthorizationError, match="Viewers"):
            mgr.decommission(v["id"], "old")
