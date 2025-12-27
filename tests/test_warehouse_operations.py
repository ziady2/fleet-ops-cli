import pytest

from fleet_ops.exceptions import (
    AuthenticationError,
    NotFoundError,
    ValidationError,
)
from fleet_ops.warehouse_operations import WarehouseOperationsManager


class TestWarehouseOperations:
    def test_create(self, tmp_storage, default_config):
        mgr = WarehouseOperationsManager(tmp_storage, default_config)
        w = mgr.create(
            {
                "item_code": "WH-001",
                "item_name": "Brake Pads",
                "quantity": 100,
                "warehouse_id": "W-01",
            }
        )
        assert w["item_code"] == "WH-001"
        assert "id" in w
        assert "created_at" in w

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = WarehouseOperationsManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"item_code": "X"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = WarehouseOperationsManager(tmp_storage, default_config)
        w = mgr.create(
            {
                "item_code": "WH-001",
                "item_name": "Brake Pads",
                "quantity": 100,
                "warehouse_id": "W-01",
            }
        )
        with pytest.raises(ValueError, match="protected"):
            mgr.update(w["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = WarehouseOperationsManager(tmp_storage, default_config)
        w = mgr.create(
            {
                "item_code": "WH-001",
                "item_name": "Brake Pads",
                "quantity": 100,
                "warehouse_id": "W-01",
            }
        )
        with pytest.raises(ValueError, match="Unknown"):
            mgr.update(w["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = WarehouseOperationsManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(
                {
                    "item_code": "WH-001",
                    "item_name": "X" * 250,
                    "quantity": 100,
                    "warehouse_id": "W-01",
                }
            )

    def test_adjust_quantity(self, tmp_storage, default_config):
        mgr = WarehouseOperationsManager(tmp_storage, default_config)
        w = mgr.create(
            {
                "item_code": "WH-001",
                "item_name": "Brake Pads",
                "quantity": 100,
                "warehouse_id": "W-01",
            }
        )
        result = mgr.adjust_quantity(w["id"], 50)
        assert result["quantity"] == 150

    def test_adjust_quantity_not_found(self, tmp_storage, default_config):
        mgr = WarehouseOperationsManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.adjust_quantity("fake-id", 10)

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = WarehouseOperationsManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = WarehouseOperationsManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = WarehouseOperationsManager(tmp_storage, default_config)
        mgr.create(
            {
                "item_code": "WH-001",
                "item_name": "Brake Pads",
                "quantity": 100,
                "warehouse_id": "W-01",
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_get(self, tmp_storage, default_config):
        mgr = WarehouseOperationsManager(tmp_storage, default_config)
        w = mgr.create(
            {
                "item_code": "WH-001",
                "item_name": "Brake Pads",
                "quantity": 100,
                "warehouse_id": "W-01",
            }
        )
        found = mgr.get(w["id"])
        assert found is not None
        assert found["id"] == w["id"]

    def test_get_not_found(self, tmp_storage, default_config):
        mgr = WarehouseOperationsManager(tmp_storage, default_config)
        assert mgr.get("nonexistent") is None

    def test_delete(self, tmp_storage, default_config):
        mgr = WarehouseOperationsManager(tmp_storage, default_config)
        w = mgr.create(
            {
                "item_code": "WH-001",
                "item_name": "Brake Pads",
                "quantity": 100,
                "warehouse_id": "W-01",
            }
        )
        assert mgr.delete(w["id"]) is True
        assert mgr.get(w["id"]) is None

    def test_access_denied(self, tmp_storage):
        mgr = WarehouseOperationsManager(tmp_storage, {})
        with pytest.raises(AuthenticationError):
            mgr.list_items()

    def test_list_items(self, tmp_storage, default_config):
        mgr = WarehouseOperationsManager(tmp_storage, default_config)
        mgr.create(
            {
                "item_code": "WH-001",
                "item_name": "Brake Pads",
                "quantity": 100,
                "warehouse_id": "W-01",
            }
        )
        items = mgr.list_items()
        assert len(items) == 1
