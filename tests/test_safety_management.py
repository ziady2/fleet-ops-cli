import pytest

from fleet_ops.exceptions import (
    AuthenticationError,
    NotFoundError,
    ValidationError,
)
from fleet_ops.safety_management import SafetyManagementManager


class TestSafetyManagement:
    def test_create(self, tmp_storage, default_config):
        mgr = SafetyManagementManager(tmp_storage, default_config)
        s = mgr.create(
            {
                "incident_type": "collision",
                "date": "2025-04-01",
                "location": "Highway 101",
                "severity": "minor",
            }
        )
        assert s["incident_type"] == "collision"
        assert "id" in s
        assert "created_at" in s

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = SafetyManagementManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"incident_type": "X"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = SafetyManagementManager(tmp_storage, default_config)
        s = mgr.create(
            {
                "incident_type": "collision",
                "date": "2025-04-01",
                "location": "Highway 101",
                "severity": "minor",
            }
        )
        with pytest.raises(ValueError, match="protected"):
            mgr.update(s["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = SafetyManagementManager(tmp_storage, default_config)
        s = mgr.create(
            {
                "incident_type": "collision",
                "date": "2025-04-01",
                "location": "Highway 101",
                "severity": "minor",
            }
        )
        with pytest.raises(ValueError, match="Unknown"):
            mgr.update(s["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = SafetyManagementManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(
                {
                    "incident_type": "X" * 150,
                    "date": "2025-04-01",
                    "location": "Highway 101",
                    "severity": "minor",
                }
            )

    def test_update_investigation(self, tmp_storage, default_config):
        mgr = SafetyManagementManager(tmp_storage, default_config)
        s = mgr.create(
            {
                "incident_type": "collision",
                "date": "2025-04-01",
                "location": "Highway 101",
                "severity": "minor",
            }
        )
        result = mgr.update_investigation(s["id"], "completed")
        assert result["investigation_status"] == "completed"

    def test_update_investigation_not_found(self, tmp_storage, default_config):
        mgr = SafetyManagementManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.update_investigation("fake-id", "completed")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = SafetyManagementManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = SafetyManagementManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = SafetyManagementManager(tmp_storage, default_config)
        mgr.create(
            {
                "incident_type": "collision",
                "date": "2025-04-01",
                "location": "Highway 101",
                "severity": "minor",
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_get(self, tmp_storage, default_config):
        mgr = SafetyManagementManager(tmp_storage, default_config)
        s = mgr.create(
            {
                "incident_type": "collision",
                "date": "2025-04-01",
                "location": "Highway 101",
                "severity": "minor",
            }
        )
        found = mgr.get(s["id"])
        assert found is not None
        assert found["id"] == s["id"]

    def test_get_not_found(self, tmp_storage, default_config):
        mgr = SafetyManagementManager(tmp_storage, default_config)
        assert mgr.get("nonexistent") is None

    def test_delete(self, tmp_storage, default_config):
        mgr = SafetyManagementManager(tmp_storage, default_config)
        s = mgr.create(
            {
                "incident_type": "collision",
                "date": "2025-04-01",
                "location": "Highway 101",
                "severity": "minor",
            }
        )
        assert mgr.delete(s["id"]) is True
        assert mgr.get(s["id"]) is None

    def test_access_denied(self, tmp_storage):
        mgr = SafetyManagementManager(tmp_storage, {})
        with pytest.raises(AuthenticationError):
            mgr.list_items()

    def test_list_items(self, tmp_storage, default_config):
        mgr = SafetyManagementManager(tmp_storage, default_config)
        mgr.create(
            {
                "incident_type": "collision",
                "date": "2025-04-01",
                "location": "Highway 101",
                "severity": "minor",
            }
        )
        items = mgr.list_items()
        assert len(items) == 1
