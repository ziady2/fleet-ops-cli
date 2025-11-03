"""Tests for fleet_relay_planning."""

import pytest

from fleet_ops.exceptions import NotFoundError, ValidationError
from fleet_ops.fleet_relay_planning import FleetRelayPlanningManager


class TestFleetRelayPlanning:
    def test_create(self, tmp_storage, default_config):
        mgr = FleetRelayPlanningManager(tmp_storage, default_config)
        result = mgr.create({"route_id": "RT-001", "total_distance_km": 1500.0, "relay_count": 3, "origin": "Chicago"})
        assert result["route_id"] == "RT-001"
        assert "id" in result
        assert "created_at" in result

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = FleetRelayPlanningManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"route_id": "X"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = FleetRelayPlanningManager(tmp_storage, default_config)
        item = mgr.create({"route_id": "RT-001", "total_distance_km": 1500.0, "relay_count": 3, "origin": "Chicago"})
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = FleetRelayPlanningManager(tmp_storage, default_config)
        item = mgr.create({"route_id": "RT-001", "total_distance_km": 1500.0, "relay_count": 3, "origin": "Chicago"})
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = FleetRelayPlanningManager(tmp_storage, default_config)
        bad_data = dict({"route_id": "RT-001", "total_distance_km": 1500.0, "relay_count": 3, "origin": "Chicago"})
        bad_data["route_id"] = "X" * 150
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(bad_data)

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = FleetRelayPlanningManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = FleetRelayPlanningManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = FleetRelayPlanningManager(tmp_storage, default_config)
        mgr.create({"route_id": "RT-001", "total_distance_km": 1500.0, "relay_count": 3, "origin": "Chicago"})
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_record_handoff_not_found(self, tmp_storage, default_config):
        mgr = FleetRelayPlanningManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.record_handoff("fake-id", 30)
