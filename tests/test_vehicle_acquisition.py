"""Tests for VehicleAcquisitionManager."""

import pytest

from fleet_ops.vehicle_acquisition import VehicleAcquisitionManager
from fleet_ops.exceptions import NotFoundError, ValidationError


class TestVehicleAcquisitionManager:
    def test_create(self, tmp_storage, default_config):
        mgr = VehicleAcquisitionManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "acquisition_type": "test-acquisition_type",
                "make": "test-make",
                "model": "test-model",
                "vehicle_type": "test-vehicle_type",
            }
        )
        assert "id" in item
        assert "created_at" in item

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = VehicleAcquisitionManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"acquisition_type": "x"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = VehicleAcquisitionManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "acquisition_type": "test-acquisition_type",
                "make": "test-make",
                "model": "test-model",
                "vehicle_type": "test-vehicle_type",
            }
        )
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = VehicleAcquisitionManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "acquisition_type": "test-acquisition_type",
                "make": "test-make",
                "model": "test-model",
                "vehicle_type": "test-vehicle_type",
            }
        )
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = VehicleAcquisitionManager(tmp_storage, default_config)
        data = {
            "acquisition_type": "test-acquisition_type",
            "make": "test-make",
            "model": "test-model",
            "vehicle_type": "test-vehicle_type",
        }
        data["make"] = "X" * 110
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(data)

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = VehicleAcquisitionManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = VehicleAcquisitionManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = VehicleAcquisitionManager(tmp_storage, default_config)
        mgr.create(
            {
                "acquisition_type": "test-acquisition_type",
                "make": "test-make",
                "model": "test-model",
                "vehicle_type": "test-vehicle_type",
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) >= 1
        assert audits[0]["action"] == "create"

    def test_access_denied(self, tmp_storage):
        mgr = VehicleAcquisitionManager(tmp_storage, {})
        from fleet_ops.exceptions import AuthenticationError

        with pytest.raises(AuthenticationError):
            mgr.create(
                {
                    "acquisition_type": "test-acquisition_type",
                    "make": "test-make",
                    "model": "test-model",
                    "vehicle_type": "test-vehicle_type",
                }
            )

    def test_total_cost_of_acquisition(self, tmp_storage, default_config):
        mgr = VehicleAcquisitionManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "acquisition_type": "test-acquisition_type",
                "make": "test-make",
                "model": "test-model",
                "vehicle_type": "test-vehicle_type",
            }
        )
        result = mgr.total_cost_of_acquisition(item["id"])
        assert result is not None

    def test_approve_acquisition_not_found(self, tmp_storage, default_config):
        mgr = VehicleAcquisitionManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.approve_acquisition("fake-id", "admin")
