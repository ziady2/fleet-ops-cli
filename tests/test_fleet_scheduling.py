"""Tests for FleetSchedulingManager."""

import pytest

from fleet_ops.fleet_scheduling import FleetSchedulingManager
from fleet_ops.exceptions import NotFoundError, ValidationError


class TestFleetSchedulingManager:
    def test_create(self, tmp_storage, default_config):
        mgr = FleetSchedulingManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "driver_id": "t-driver_i",
                "route_id": "t-route_id",
                "schedule_name": "t-schedule",
                "vehicle_id": "t-vehicle_",
            }
        )
        assert "id" in item
        assert "created_at" in item

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = FleetSchedulingManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"driver_id": "x"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = FleetSchedulingManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "driver_id": "t-driver_i",
                "route_id": "t-route_id",
                "schedule_name": "t-schedule",
                "vehicle_id": "t-vehicle_",
            }
        )
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = FleetSchedulingManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "driver_id": "t-driver_i",
                "route_id": "t-route_id",
                "schedule_name": "t-schedule",
                "vehicle_id": "t-vehicle_",
            }
        )
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = FleetSchedulingManager(tmp_storage, default_config)
        data = {
            "driver_id": "t-driver_i",
            "route_id": "t-route_id",
            "schedule_name": "t-schedule",
            "vehicle_id": "t-vehicle_",
        }
        data["schedule_name"] = "X" * 210
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(data)

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = FleetSchedulingManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_pagination(self, tmp_storage, default_config):
        mgr = FleetSchedulingManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = FleetSchedulingManager(tmp_storage, default_config)
        mgr.create(
            {
                "driver_id": "t-driver_i",
                "route_id": "t-route_id",
                "schedule_name": "t-schedule",
                "vehicle_id": "t-vehicle_",
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) >= 1

    def test_mark_completed_not_found(self, tmp_storage, default_config):
        mgr = FleetSchedulingManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.mark_completed("fake-id", 8.0)
