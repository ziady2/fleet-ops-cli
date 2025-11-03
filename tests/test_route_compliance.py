"""Tests for RouteComplianceManager."""

import pytest

from fleet_ops.exceptions import ValidationError
from fleet_ops.route_compliance import RouteComplianceManager


class TestRouteComplianceManager:
    def test_create(self, tmp_storage, default_config):
        mgr = RouteComplianceManager(tmp_storage, default_config)
        item = mgr.create({"check_date": "t-check_da", "compliance_type": "t-complian", "route_id": "t-route_id"})
        assert "id" in item
        assert "created_at" in item

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = RouteComplianceManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"check_date": "x"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = RouteComplianceManager(tmp_storage, default_config)
        item = mgr.create({"check_date": "t-check_da", "compliance_type": "t-complian", "route_id": "t-route_id"})
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = RouteComplianceManager(tmp_storage, default_config)
        item = mgr.create({"check_date": "t-check_da", "compliance_type": "t-complian", "route_id": "t-route_id"})
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = RouteComplianceManager(tmp_storage, default_config)
        data = {"check_date": "t-check_da", "compliance_type": "t-complian", "route_id": "t-route_id"}
        data["route_id"] = "X" * 110
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(data)

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = RouteComplianceManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_pagination(self, tmp_storage, default_config):
        mgr = RouteComplianceManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = RouteComplianceManager(tmp_storage, default_config)
        mgr.create({"check_date": "t-check_da", "compliance_type": "t-complian", "route_id": "t-route_id"})
        audits = tmp_storage.load("audit_log")
        assert len(audits) >= 1

    def test_record_check_invalid_score(self, tmp_storage, default_config):
        mgr = RouteComplianceManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Score must be"):
            mgr.record_check("route-1", "safety", 150.0)
