import pytest

from fleet_ops.exceptions import (
    AuthenticationError,
    NotFoundError,
    ValidationError,
)
from fleet_ops.fleet_inventory import FleetInventoryManager


class TestFleetInventory:
    def test_create(self, tmp_storage, default_config):
        mgr = FleetInventoryManager(tmp_storage, default_config)
        a = mgr.create(
            {
                "asset_tag": "AST-001",
                "asset_type": "vehicle",
                "description": "Delivery truck",
                "acquisition_date": "2025-01-15",
            }
        )
        assert a["asset_tag"] == "AST-001"
        assert "id" in a
        assert "created_at" in a

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = FleetInventoryManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"asset_tag": "X"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = FleetInventoryManager(tmp_storage, default_config)
        a = mgr.create(
            {
                "asset_tag": "AST-001",
                "asset_type": "vehicle",
                "description": "Delivery truck",
                "acquisition_date": "2025-01-15",
            }
        )
        with pytest.raises(ValueError, match="protected"):
            mgr.update(a["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = FleetInventoryManager(tmp_storage, default_config)
        a = mgr.create(
            {
                "asset_tag": "AST-001",
                "asset_type": "vehicle",
                "description": "Delivery truck",
                "acquisition_date": "2025-01-15",
            }
        )
        with pytest.raises(ValueError, match="Unknown"):
            mgr.update(a["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = FleetInventoryManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(
                {
                    "asset_tag": "AST-001",
                    "asset_type": "vehicle",
                    "description": "X" * 550,
                    "acquisition_date": "2025-01-15",
                }
            )

    def test_assign_asset(self, tmp_storage, default_config):
        mgr = FleetInventoryManager(tmp_storage, default_config)
        a = mgr.create(
            {
                "asset_tag": "AST-001",
                "asset_type": "vehicle",
                "description": "Delivery truck",
                "acquisition_date": "2025-01-15",
            }
        )
        result = mgr.assign_asset(a["id"], "Operations")
        assert result["assigned_to"] == "Operations"

    def test_assign_asset_not_found(self, tmp_storage, default_config):
        mgr = FleetInventoryManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.assign_asset("fake-id", "Ops")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = FleetInventoryManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = FleetInventoryManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = FleetInventoryManager(tmp_storage, default_config)
        mgr.create(
            {
                "asset_tag": "AST-001",
                "asset_type": "vehicle",
                "description": "Delivery truck",
                "acquisition_date": "2025-01-15",
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_get(self, tmp_storage, default_config):
        mgr = FleetInventoryManager(tmp_storage, default_config)
        a = mgr.create(
            {
                "asset_tag": "AST-001",
                "asset_type": "vehicle",
                "description": "Delivery truck",
                "acquisition_date": "2025-01-15",
            }
        )
        found = mgr.get(a["id"])
        assert found is not None
        assert found["id"] == a["id"]

    def test_get_not_found(self, tmp_storage, default_config):
        mgr = FleetInventoryManager(tmp_storage, default_config)
        assert mgr.get("nonexistent") is None

    def test_delete(self, tmp_storage, default_config):
        mgr = FleetInventoryManager(tmp_storage, default_config)
        a = mgr.create(
            {
                "asset_tag": "AST-001",
                "asset_type": "vehicle",
                "description": "Delivery truck",
                "acquisition_date": "2025-01-15",
            }
        )
        assert mgr.delete(a["id"]) is True
        assert mgr.get(a["id"]) is None

    def test_access_denied(self, tmp_storage):
        mgr = FleetInventoryManager(tmp_storage, {})
        with pytest.raises(AuthenticationError):
            mgr.list_items()

    def test_list_items(self, tmp_storage, default_config):
        mgr = FleetInventoryManager(tmp_storage, default_config)
        mgr.create(
            {
                "asset_tag": "AST-001",
                "asset_type": "vehicle",
                "description": "Delivery truck",
                "acquisition_date": "2025-01-15",
            }
        )
        items = mgr.list_items()
        assert len(items) == 1
