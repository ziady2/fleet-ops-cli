import pytest

from fleet_ops.exceptions import (
    AuthenticationError,
    NotFoundError,
    ValidationError,
)
from fleet_ops.permit_management import PermitManagementManager


class TestPermitManagement:
    def test_create(self, tmp_storage, default_config):
        mgr = PermitManagementManager(tmp_storage, default_config)
        p = mgr.create(
            {
                "permit_type": "oversize",
                "permit_number": "PRM-001",
                "vehicle_id": "v-001",
                "issue_date": "2025-01-01",
            }
        )
        assert p["permit_type"] == "oversize"
        assert "id" in p
        assert "created_at" in p

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = PermitManagementManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"permit_type": "X"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = PermitManagementManager(tmp_storage, default_config)
        p = mgr.create(
            {
                "permit_type": "oversize",
                "permit_number": "PRM-001",
                "vehicle_id": "v-001",
                "issue_date": "2025-01-01",
            }
        )
        with pytest.raises(ValueError, match="protected"):
            mgr.update(p["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = PermitManagementManager(tmp_storage, default_config)
        p = mgr.create(
            {
                "permit_type": "oversize",
                "permit_number": "PRM-001",
                "vehicle_id": "v-001",
                "issue_date": "2025-01-01",
            }
        )
        with pytest.raises(ValueError, match="Unknown"):
            mgr.update(p["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = PermitManagementManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(
                {
                    "permit_type": "oversize",
                    "permit_number": "X" * 150,
                    "vehicle_id": "v-001",
                    "issue_date": "2025-01-01",
                }
            )

    def test_renew_permit(self, tmp_storage, default_config):
        mgr = PermitManagementManager(tmp_storage, default_config)
        p = mgr.create(
            {
                "permit_type": "oversize",
                "permit_number": "PRM-001",
                "vehicle_id": "v-001",
                "issue_date": "2025-01-01",
            }
        )
        result = mgr.renew_permit(p["id"], "2026-12-31")
        assert result["expiry_date"] == "2026-12-31"

    def test_renew_permit_not_found(self, tmp_storage, default_config):
        mgr = PermitManagementManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.renew_permit("fake-id", "2026-12-31")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = PermitManagementManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = PermitManagementManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = PermitManagementManager(tmp_storage, default_config)
        mgr.create(
            {
                "permit_type": "oversize",
                "permit_number": "PRM-001",
                "vehicle_id": "v-001",
                "issue_date": "2025-01-01",
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_get(self, tmp_storage, default_config):
        mgr = PermitManagementManager(tmp_storage, default_config)
        p = mgr.create(
            {
                "permit_type": "oversize",
                "permit_number": "PRM-001",
                "vehicle_id": "v-001",
                "issue_date": "2025-01-01",
            }
        )
        found = mgr.get(p["id"])
        assert found is not None
        assert found["id"] == p["id"]

    def test_get_not_found(self, tmp_storage, default_config):
        mgr = PermitManagementManager(tmp_storage, default_config)
        assert mgr.get("nonexistent") is None

    def test_delete(self, tmp_storage, default_config):
        mgr = PermitManagementManager(tmp_storage, default_config)
        p = mgr.create(
            {
                "permit_type": "oversize",
                "permit_number": "PRM-001",
                "vehicle_id": "v-001",
                "issue_date": "2025-01-01",
            }
        )
        assert mgr.delete(p["id"]) is True
        assert mgr.get(p["id"]) is None

    def test_access_denied(self, tmp_storage):
        mgr = PermitManagementManager(tmp_storage, {})
        with pytest.raises(AuthenticationError):
            mgr.list_items()

    def test_list_items(self, tmp_storage, default_config):
        mgr = PermitManagementManager(tmp_storage, default_config)
        mgr.create(
            {
                "permit_type": "oversize",
                "permit_number": "PRM-001",
                "vehicle_id": "v-001",
                "issue_date": "2025-01-01",
            }
        )
        items = mgr.list_items()
        assert len(items) == 1
