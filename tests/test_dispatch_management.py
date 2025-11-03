"""Tests for dispatch management manager."""

import pytest

from fleet_ops.dispatch_management import DispatchManagementManager
from fleet_ops.exceptions import NotFoundError, ValidationError


class TestDispatchManagement:
    def test_create_dispatch(self, tmp_storage, default_config):
        mgr = DispatchManagementManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "dispatch_id": "DSP-001",
                "origin": "Warehouse A",
                "destination": "Customer B",
            }
        )
        assert item["dispatch_id"] == "DSP-001"
        assert "id" in item

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = DispatchManagementManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"dispatch_id": "X"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = DispatchManagementManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "dispatch_id": "DSP-001",
                "origin": "A",
                "destination": "B",
            }
        )
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = DispatchManagementManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "dispatch_id": "DSP-001",
                "origin": "A",
                "destination": "B",
            }
        )
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = DispatchManagementManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(
                {
                    "dispatch_id": "X" * 200,
                    "origin": "A",
                    "destination": "B",
                }
            )

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = DispatchManagementManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = DispatchManagementManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = DispatchManagementManager(tmp_storage, default_config)
        mgr.create(
            {
                "dispatch_id": "DSP-001",
                "origin": "A",
                "destination": "B",
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_assign_dispatch_not_found(self, tmp_storage, default_config):
        mgr = DispatchManagementManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.assign_dispatch("fake-id", "d1", "v1")
