"""Tests for fleet_client_portal."""

import pytest

from fleet_ops.exceptions import NotFoundError, ValidationError
from fleet_ops.fleet_client_portal import FleetClientPortalManager


class TestFleetClientPortal:
    def test_create(self, tmp_storage, default_config):
        mgr = FleetClientPortalManager(tmp_storage, default_config)
        result = mgr.create(
            {
                "client_id": "CLT-001",
                "company_name": "Acme Corp",
                "contact_email": "info@acme.com",
                "plan_type": "premium",
            }
        )
        assert result["client_id"] == "CLT-001"
        assert "id" in result
        assert "created_at" in result

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = FleetClientPortalManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"client_id": "X"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = FleetClientPortalManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "client_id": "CLT-001",
                "company_name": "Acme Corp",
                "contact_email": "info@acme.com",
                "plan_type": "premium",
            }
        )
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = FleetClientPortalManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "client_id": "CLT-001",
                "company_name": "Acme Corp",
                "contact_email": "info@acme.com",
                "plan_type": "premium",
            }
        )
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = FleetClientPortalManager(tmp_storage, default_config)
        bad_data = dict(
            {
                "client_id": "CLT-001",
                "company_name": "Acme Corp",
                "contact_email": "info@acme.com",
                "plan_type": "premium",
            }
        )
        bad_data["client_id"] = "X" * 150
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(bad_data)

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = FleetClientPortalManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = FleetClientPortalManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = FleetClientPortalManager(tmp_storage, default_config)
        mgr.create(
            {
                "client_id": "CLT-001",
                "company_name": "Acme Corp",
                "contact_email": "info@acme.com",
                "plan_type": "premium",
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_toggle_portal_access_not_found(self, tmp_storage, default_config):
        mgr = FleetClientPortalManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.toggle_portal_access("fake-id", True)
