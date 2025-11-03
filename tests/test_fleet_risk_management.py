"""Tests for FleetRiskManagementManager."""

import pytest

from fleet_ops.exceptions import NotFoundError, ValidationError
from fleet_ops.fleet_risk_management import FleetRiskManagementManager


class TestFleetRiskManagementManager:
    def test_create(self, tmp_storage, default_config):
        mgr = FleetRiskManagementManager(tmp_storage, default_config)
        item = mgr.create({"risk_category": "t-risk_cat", "risk_name": "t-risk_nam", "severity": "t-severity"})
        assert "id" in item
        assert "created_at" in item

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = FleetRiskManagementManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"risk_category": "x"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = FleetRiskManagementManager(tmp_storage, default_config)
        item = mgr.create({"risk_category": "t-risk_cat", "risk_name": "t-risk_nam", "severity": "t-severity"})
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = FleetRiskManagementManager(tmp_storage, default_config)
        item = mgr.create({"risk_category": "t-risk_cat", "risk_name": "t-risk_nam", "severity": "t-severity"})
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = FleetRiskManagementManager(tmp_storage, default_config)
        data = {"risk_category": "t-risk_cat", "risk_name": "t-risk_nam", "severity": "t-severity"}
        data["risk_name"] = "X" * 210
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(data)

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = FleetRiskManagementManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_pagination(self, tmp_storage, default_config):
        mgr = FleetRiskManagementManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = FleetRiskManagementManager(tmp_storage, default_config)
        mgr.create({"risk_category": "t-risk_cat", "risk_name": "t-risk_nam", "severity": "t-severity"})
        audits = tmp_storage.load("audit_log")
        assert len(audits) >= 1

    def test_mitigate_risk_not_found(self, tmp_storage, default_config):
        mgr = FleetRiskManagementManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.mitigate_risk("fake-id", "test strategy", 1000.0)
