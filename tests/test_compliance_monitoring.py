import pytest

from fleet_ops.compliance_monitoring import ComplianceMonitoringManager
from fleet_ops.exceptions import (
    AuthenticationError,
    NotFoundError,
    ValidationError,
)


class TestComplianceMonitoring:
    def test_create(self, tmp_storage, default_config):
        mgr = ComplianceMonitoringManager(tmp_storage, default_config)
        r = mgr.create(
            {
                "entity_id": "e-001",
                "entity_type": "vehicle",
                "regulation": "DOT-001",
                "compliance_status": "compliant",
            }
        )
        assert r["entity_id"] == "e-001"
        assert "id" in r
        assert "created_at" in r

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = ComplianceMonitoringManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"entity_id": "X"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = ComplianceMonitoringManager(tmp_storage, default_config)
        r = mgr.create(
            {
                "entity_id": "e-001",
                "entity_type": "vehicle",
                "regulation": "DOT-001",
                "compliance_status": "compliant",
            }
        )
        with pytest.raises(ValueError, match="protected"):
            mgr.update(r["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = ComplianceMonitoringManager(tmp_storage, default_config)
        r = mgr.create(
            {
                "entity_id": "e-001",
                "entity_type": "vehicle",
                "regulation": "DOT-001",
                "compliance_status": "compliant",
            }
        )
        with pytest.raises(ValueError, match="Unknown"):
            mgr.update(r["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = ComplianceMonitoringManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(
                {
                    "entity_id": "e-001",
                    "entity_type": "vehicle",
                    "regulation": "X" * 250,
                    "compliance_status": "compliant",
                }
            )

    def test_update_status(self, tmp_storage, default_config):
        mgr = ComplianceMonitoringManager(tmp_storage, default_config)
        r = mgr.create(
            {
                "entity_id": "e-001",
                "entity_type": "vehicle",
                "regulation": "DOT-001",
                "compliance_status": "compliant",
            }
        )
        result = mgr.update_status(r["id"], "non_compliant")
        assert result["compliance_status"] == "non_compliant"

    def test_update_status_not_found(self, tmp_storage, default_config):
        mgr = ComplianceMonitoringManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.update_status("fake-id", "non_compliant")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = ComplianceMonitoringManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = ComplianceMonitoringManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = ComplianceMonitoringManager(tmp_storage, default_config)
        mgr.create(
            {
                "entity_id": "e-001",
                "entity_type": "vehicle",
                "regulation": "DOT-001",
                "compliance_status": "compliant",
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_get(self, tmp_storage, default_config):
        mgr = ComplianceMonitoringManager(tmp_storage, default_config)
        r = mgr.create(
            {
                "entity_id": "e-001",
                "entity_type": "vehicle",
                "regulation": "DOT-001",
                "compliance_status": "compliant",
            }
        )
        found = mgr.get(r["id"])
        assert found is not None
        assert found["id"] == r["id"]

    def test_get_not_found(self, tmp_storage, default_config):
        mgr = ComplianceMonitoringManager(tmp_storage, default_config)
        assert mgr.get("nonexistent") is None

    def test_delete(self, tmp_storage, default_config):
        mgr = ComplianceMonitoringManager(tmp_storage, default_config)
        r = mgr.create(
            {
                "entity_id": "e-001",
                "entity_type": "vehicle",
                "regulation": "DOT-001",
                "compliance_status": "compliant",
            }
        )
        assert mgr.delete(r["id"]) is True
        assert mgr.get(r["id"]) is None

    def test_access_denied(self, tmp_storage):
        mgr = ComplianceMonitoringManager(tmp_storage, {})
        with pytest.raises(AuthenticationError):
            mgr.list_items()

    def test_list_items(self, tmp_storage, default_config):
        mgr = ComplianceMonitoringManager(tmp_storage, default_config)
        mgr.create(
            {
                "entity_id": "e-001",
                "entity_type": "vehicle",
                "regulation": "DOT-001",
                "compliance_status": "compliant",
            }
        )
        items = mgr.list_items()
        assert len(items) == 1
