"""Tests for fleet_utilization module."""

import pytest

from fleet_ops.fleet_utilization import FleetUtilizationManager
from fleet_ops.exceptions import NotFoundError, ValidationError


class TestFleetUtilizationManager:
    def test_create(self, tmp_storage, default_config):
        mgr = FleetUtilizationManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "period": "2024-Q1",
                "vehicle_id": "v-01",
                "vehicle_type": "truck",
            }
        )
        assert "id" in item
        assert "created_at" in item

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = FleetUtilizationManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = FleetUtilizationManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "period": "2024-Q1",
                "vehicle_id": "v-01",
                "vehicle_type": "truck",
            }
        )
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = FleetUtilizationManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "period": "2024-Q1",
                "vehicle_id": "v-01",
                "vehicle_type": "truck",
            }
        )
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = FleetUtilizationManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(
                {
                    "vehicle_id": "X" * 200,
                    "period": "2024-Q1",
                    "vehicle_type": "truck",
                }
            )

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = FleetUtilizationManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_pagination(self, tmp_storage, default_config):
        mgr = FleetUtilizationManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = FleetUtilizationManager(tmp_storage, default_config)
        mgr.create(
            {
                "period": "2024-Q1",
                "vehicle_id": "v-01",
                "vehicle_type": "truck",
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_set_scheduled_hours_not_found(self, tmp_storage, default_config):
        mgr = FleetUtilizationManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.set_scheduled_hours("fake-id", 8.0)
