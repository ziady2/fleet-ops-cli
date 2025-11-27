"""Tests for IncidentManagementManager."""

import pytest

from fleet_ops.incident_management import IncidentManagementManager
from fleet_ops.exceptions import NotFoundError, ValidationError


class TestIncidentManagementManager:
    def test_create(self, tmp_storage, default_config):
        mgr = IncidentManagementManager(tmp_storage, default_config)
        item = mgr.create({"incident_type": "t-incident", "reported_by": "t-reported", "severity": "t-severity"})
        assert "id" in item
        assert "created_at" in item

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = IncidentManagementManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"incident_type": "x"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = IncidentManagementManager(tmp_storage, default_config)
        item = mgr.create({"incident_type": "t-incident", "reported_by": "t-reported", "severity": "t-severity"})
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = IncidentManagementManager(tmp_storage, default_config)
        item = mgr.create({"incident_type": "t-incident", "reported_by": "t-reported", "severity": "t-severity"})
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = IncidentManagementManager(tmp_storage, default_config)
        data = {"incident_type": "t-incident", "reported_by": "t-reported", "severity": "t-severity"}
        data["incident_type"] = "X" * 110
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(data)

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = IncidentManagementManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_pagination(self, tmp_storage, default_config):
        mgr = IncidentManagementManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = IncidentManagementManager(tmp_storage, default_config)
        mgr.create({"incident_type": "t-incident", "reported_by": "t-reported", "severity": "t-severity"})
        audits = tmp_storage.load("audit_log")
        assert len(audits) >= 1

    def test_close_investigation_not_found(self, tmp_storage, default_config):
        mgr = IncidentManagementManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.close_investigation("fake-id", "cause", "lessons")
