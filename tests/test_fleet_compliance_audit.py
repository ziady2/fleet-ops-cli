"""Tests for FleetComplianceAuditManager."""

import pytest

from fleet_ops.fleet_compliance_audit import FleetComplianceAuditManager
from fleet_ops.exceptions import ValidationError


class TestFleetComplianceAuditManager:
    def test_create(self, tmp_storage, default_config):
        mgr = FleetComplianceAuditManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "audit_date": "test-audit_date",
                "audit_type": "test-audit_type",
                "auditor_name": "test-auditor_name",
                "scope": "test-scope",
            }
        )
        assert "id" in item
        assert "created_at" in item

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = FleetComplianceAuditManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"audit_date": "x"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = FleetComplianceAuditManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "audit_date": "test-audit_date",
                "audit_type": "test-audit_type",
                "auditor_name": "test-auditor_name",
                "scope": "test-scope",
            }
        )
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = FleetComplianceAuditManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "audit_date": "test-audit_date",
                "audit_type": "test-audit_type",
                "auditor_name": "test-auditor_name",
                "scope": "test-scope",
            }
        )
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = FleetComplianceAuditManager(tmp_storage, default_config)
        data = {
            "audit_date": "test-audit_date",
            "audit_type": "test-audit_type",
            "auditor_name": "test-auditor_name",
            "scope": "test-scope",
        }
        data["audit_type"] = "X" * 110
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(data)

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = FleetComplianceAuditManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = FleetComplianceAuditManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = FleetComplianceAuditManager(tmp_storage, default_config)
        mgr.create(
            {
                "audit_date": "test-audit_date",
                "audit_type": "test-audit_type",
                "auditor_name": "test-auditor_name",
                "scope": "test-scope",
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) >= 1
        assert audits[0]["action"] == "create"

    def test_access_denied(self, tmp_storage):
        mgr = FleetComplianceAuditManager(tmp_storage, {})
        from fleet_ops.exceptions import AuthenticationError

        with pytest.raises(AuthenticationError):
            mgr.create(
                {
                    "audit_date": "test-audit_date",
                    "audit_type": "test-audit_type",
                    "auditor_name": "test-auditor_name",
                    "scope": "test-scope",
                }
            )

    def test_compliance_score_trend(self, tmp_storage, default_config):
        mgr = FleetComplianceAuditManager(tmp_storage, default_config)
        mgr.create(
            {
                "audit_date": "test-audit_date",
                "audit_type": "test-audit_type",
                "auditor_name": "test-auditor_name",
                "scope": "test-scope",
            }
        )
        result = mgr.compliance_score_trend()
        assert result is not None
