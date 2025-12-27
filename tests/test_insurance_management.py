import pytest

from fleet_ops.exceptions import (
    AuthenticationError,
    NotFoundError,
    ValidationError,
)
from fleet_ops.insurance_management import InsuranceManagementManager


class TestInsuranceManagement:
    def test_create(self, tmp_storage, default_config):
        mgr = InsuranceManagementManager(tmp_storage, default_config)
        p = mgr.create(
            {
                "vehicle_id": "v-001",
                "provider": "SafeGuard Insurance",
                "policy_number": "POL-12345",
                "coverage_type": "comprehensive",
            }
        )
        assert p["vehicle_id"] == "v-001"
        assert "id" in p
        assert "created_at" in p

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = InsuranceManagementManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"vehicle_id": "X"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = InsuranceManagementManager(tmp_storage, default_config)
        p = mgr.create(
            {
                "vehicle_id": "v-001",
                "provider": "SafeGuard Insurance",
                "policy_number": "POL-12345",
                "coverage_type": "comprehensive",
            }
        )
        with pytest.raises(ValueError, match="protected"):
            mgr.update(p["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = InsuranceManagementManager(tmp_storage, default_config)
        p = mgr.create(
            {
                "vehicle_id": "v-001",
                "provider": "SafeGuard Insurance",
                "policy_number": "POL-12345",
                "coverage_type": "comprehensive",
            }
        )
        with pytest.raises(ValueError, match="Unknown"):
            mgr.update(p["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = InsuranceManagementManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(
                {
                    "vehicle_id": "v-001",
                    "provider": "X" * 250,
                    "policy_number": "POL-12345",
                    "coverage_type": "comprehensive",
                }
            )

    def test_renew_policy(self, tmp_storage, default_config):
        mgr = InsuranceManagementManager(tmp_storage, default_config)
        p = mgr.create(
            {
                "vehicle_id": "v-001",
                "provider": "SafeGuard Insurance",
                "policy_number": "POL-12345",
                "coverage_type": "comprehensive",
            }
        )
        result = mgr.renew_policy(p["id"], "2026-12-31")
        assert result["end_date"] == "2026-12-31"

    def test_renew_policy_not_found(self, tmp_storage, default_config):
        mgr = InsuranceManagementManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.renew_policy("fake-id", "2026-12-31")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = InsuranceManagementManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = InsuranceManagementManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = InsuranceManagementManager(tmp_storage, default_config)
        mgr.create(
            {
                "vehicle_id": "v-001",
                "provider": "SafeGuard Insurance",
                "policy_number": "POL-12345",
                "coverage_type": "comprehensive",
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_get(self, tmp_storage, default_config):
        mgr = InsuranceManagementManager(tmp_storage, default_config)
        p = mgr.create(
            {
                "vehicle_id": "v-001",
                "provider": "SafeGuard Insurance",
                "policy_number": "POL-12345",
                "coverage_type": "comprehensive",
            }
        )
        found = mgr.get(p["id"])
        assert found is not None
        assert found["id"] == p["id"]

    def test_get_not_found(self, tmp_storage, default_config):
        mgr = InsuranceManagementManager(tmp_storage, default_config)
        assert mgr.get("nonexistent") is None

    def test_delete(self, tmp_storage, default_config):
        mgr = InsuranceManagementManager(tmp_storage, default_config)
        p = mgr.create(
            {
                "vehicle_id": "v-001",
                "provider": "SafeGuard Insurance",
                "policy_number": "POL-12345",
                "coverage_type": "comprehensive",
            }
        )
        assert mgr.delete(p["id"]) is True
        assert mgr.get(p["id"]) is None

    def test_access_denied(self, tmp_storage):
        mgr = InsuranceManagementManager(tmp_storage, {})
        with pytest.raises(AuthenticationError):
            mgr.list_items()

    def test_list_items(self, tmp_storage, default_config):
        mgr = InsuranceManagementManager(tmp_storage, default_config)
        mgr.create(
            {
                "vehicle_id": "v-001",
                "provider": "SafeGuard Insurance",
                "policy_number": "POL-12345",
                "coverage_type": "comprehensive",
            }
        )
        items = mgr.list_items()
        assert len(items) == 1
