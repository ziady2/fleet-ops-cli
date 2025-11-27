"""Tests for fleet refrigeration monitoring."""

import pytest

from fleet_ops.fleet_refrigeration_monitoring import (
    FleetRefrigerationMonitoringManager,
)
from fleet_ops.exceptions import NotFoundError, ValidationError


class TestFleetRefrigerationMonitoring:
    def test_create(self, tmp_storage, default_config):
        mgr = FleetRefrigerationMonitoringManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "unit_id": "REF-001",
                "vehicle_id": "V-001",
                "cargo_type": "frozen",
            }
        )
        assert item["unit_id"] == "REF-001"
        assert "id" in item

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = FleetRefrigerationMonitoringManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"unit_id": "REF-001"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = FleetRefrigerationMonitoringManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "unit_id": "REF-001",
                "vehicle_id": "V-001",
                "cargo_type": "frozen",
            }
        )
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = FleetRefrigerationMonitoringManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "unit_id": "REF-001",
                "vehicle_id": "V-001",
                "cargo_type": "frozen",
            }
        )
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = FleetRefrigerationMonitoringManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(
                {
                    "unit_id": "R" * 200,
                    "vehicle_id": "V-001",
                    "cargo_type": "frozen",
                }
            )

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = FleetRefrigerationMonitoringManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = FleetRefrigerationMonitoringManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = FleetRefrigerationMonitoringManager(tmp_storage, default_config)
        mgr.create(
            {
                "unit_id": "REF-001",
                "vehicle_id": "V-001",
                "cargo_type": "frozen",
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_record_excursion_not_found(self, tmp_storage, default_config):
        mgr = FleetRefrigerationMonitoringManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.record_excursion("fake-id", -25.0)
