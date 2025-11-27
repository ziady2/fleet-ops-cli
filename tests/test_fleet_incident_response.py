"""Tests for fleet_incident_response."""

import pytest

from fleet_ops.fleet_incident_response import FleetIncidentResponseManager
from fleet_ops.exceptions import NotFoundError, ValidationError


class TestFleetIncidentResponse:
    def test_create(self, tmp_storage, default_config):
        mgr = FleetIncidentResponseManager(tmp_storage, default_config)
        result = mgr.create(
            {
                "incident_type": "collision",
                "severity": "high",
                "reported_by": "John Smith",
                "location": "Highway 101 Mile 42",
            }
        )
        assert result["incident_type"] == "collision"
        assert "id" in result
        assert "created_at" in result

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = FleetIncidentResponseManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"incident_type": "X"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = FleetIncidentResponseManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "incident_type": "collision",
                "severity": "high",
                "reported_by": "John Smith",
                "location": "Highway 101 Mile 42",
            }
        )
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = FleetIncidentResponseManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "incident_type": "collision",
                "severity": "high",
                "reported_by": "John Smith",
                "location": "Highway 101 Mile 42",
            }
        )
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = FleetIncidentResponseManager(tmp_storage, default_config)
        bad_data = dict(
            {
                "incident_type": "collision",
                "severity": "high",
                "reported_by": "John Smith",
                "location": "Highway 101 Mile 42",
            }
        )
        bad_data["incident_type"] = "X" * 200
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(bad_data)

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = FleetIncidentResponseManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = FleetIncidentResponseManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = FleetIncidentResponseManager(tmp_storage, default_config)
        mgr.create(
            {
                "incident_type": "collision",
                "severity": "high",
                "reported_by": "John Smith",
                "location": "Highway 101 Mile 42",
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_resolve_incident_not_found(self, tmp_storage, default_config):
        mgr = FleetIncidentResponseManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.resolve_incident("fake-id", "Driver error", "Retraining scheduled")
