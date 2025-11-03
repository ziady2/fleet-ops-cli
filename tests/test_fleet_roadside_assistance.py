"""Tests for fleet roadside assistance."""

import pytest

from fleet_ops.exceptions import NotFoundError, ValidationError
from fleet_ops.fleet_roadside_assistance import FleetRoadsideAssistanceManager


class TestFleetRoadsideAssistance:
    def test_create(self, tmp_storage, default_config):
        mgr = FleetRoadsideAssistanceManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "call_id": "RSA-001",
                "vehicle_id": "V-001",
                "breakdown_type": "flat_tire",
            }
        )
        assert item["breakdown_type"] == "flat_tire"
        assert "id" in item

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = FleetRoadsideAssistanceManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"call_id": "RSA-001"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = FleetRoadsideAssistanceManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "call_id": "RSA-001",
                "vehicle_id": "V-001",
                "breakdown_type": "flat_tire",
            }
        )
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = FleetRoadsideAssistanceManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "call_id": "RSA-001",
                "vehicle_id": "V-001",
                "breakdown_type": "flat_tire",
            }
        )
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = FleetRoadsideAssistanceManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(
                {
                    "call_id": "R" * 200,
                    "vehicle_id": "V-001",
                    "breakdown_type": "flat_tire",
                }
            )

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = FleetRoadsideAssistanceManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = FleetRoadsideAssistanceManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = FleetRoadsideAssistanceManager(tmp_storage, default_config)
        mgr.create(
            {
                "call_id": "RSA-001",
                "vehicle_id": "V-001",
                "breakdown_type": "flat_tire",
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_resolve_call_not_found(self, tmp_storage, default_config):
        mgr = FleetRoadsideAssistanceManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.resolve_call("fake-id", "Fixed tire", 150.0)
