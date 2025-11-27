"""Tests for fleet_parts_inventory."""

import pytest

from fleet_ops.fleet_parts_inventory import FleetPartsInventoryManager
from fleet_ops.exceptions import NotFoundError, ValidationError


class TestFleetPartsInventory:
    def test_create(self, tmp_storage, default_config):
        mgr = FleetPartsInventoryManager(tmp_storage, default_config)
        result = mgr.create(
            {"part_number": "BRK-100", "part_name": "Brake Pad Set", "category": "brakes", "quantity_on_hand": 50}
        )
        assert result["part_number"] == "BRK-100"
        assert "id" in result
        assert "created_at" in result

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = FleetPartsInventoryManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"part_number": "X"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = FleetPartsInventoryManager(tmp_storage, default_config)
        item = mgr.create(
            {"part_number": "BRK-100", "part_name": "Brake Pad Set", "category": "brakes", "quantity_on_hand": 50}
        )
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = FleetPartsInventoryManager(tmp_storage, default_config)
        item = mgr.create(
            {"part_number": "BRK-100", "part_name": "Brake Pad Set", "category": "brakes", "quantity_on_hand": 50}
        )
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = FleetPartsInventoryManager(tmp_storage, default_config)
        bad_data = dict(
            {"part_number": "BRK-100", "part_name": "Brake Pad Set", "category": "brakes", "quantity_on_hand": 50}
        )
        bad_data["part_number"] = "X" * 150
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(bad_data)

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = FleetPartsInventoryManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = FleetPartsInventoryManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = FleetPartsInventoryManager(tmp_storage, default_config)
        mgr.create(
            {"part_number": "BRK-100", "part_name": "Brake Pad Set", "category": "brakes", "quantity_on_hand": 50}
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_adjust_stock_not_found(self, tmp_storage, default_config):
        mgr = FleetPartsInventoryManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.adjust_stock("fake-id", 10, "restock")
