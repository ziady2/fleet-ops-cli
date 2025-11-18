"""Tests for fleet inventory workflows."""

import pytest

from fleet_ops.exceptions import NotFoundError, ValidationError
from fleet_ops.fleet_inventory import FleetInventoryManager
from fleet_ops.fleet_inventory_workflows import (
    archive_inventory_item,
    batch_create_inventory_items,
    bulk_update_inventory_items,
    cleanup_old_inventory_items,
    export_inventory_items_report,
    find_duplicate_inventory_items,
    restore_inventory_item,
    search_inventory_items,
)


class TestBatchCreate:
    def test_success(self, tmp_storage, default_config):
        mgr = FleetInventoryManager(tmp_storage, default_config)
        items = [
            {"acquisition_date": "val0", "asset_tag": "val1", "asset_type": "val2", "description": "val3"},
            {"acquisition_date": "val0b", "asset_tag": "val1b", "asset_type": "val2b", "description": "val3b"},
        ]
        result = batch_create_inventory_items(mgr, items)
        assert len(result["created"]) == 2
        assert result["errors"] == []

    def test_partial_failure(self, tmp_storage, default_config):
        mgr = FleetInventoryManager(tmp_storage, default_config)
        items = [{"acquisition_date": "val", "asset_tag": "val", "asset_type": "val", "description": "val"}, {}]
        result = batch_create_inventory_items(mgr, items)
        assert len(result["created"]) == 1
        assert len(result["errors"]) == 1


class TestArchiveRestore:
    def test_archive(self, tmp_storage, default_config):
        mgr = FleetInventoryManager(tmp_storage, default_config)
        item = mgr.create({"acquisition_date": "v", "asset_tag": "v", "asset_type": "v", "description": "v"})
        result = archive_inventory_item(mgr, item["id"], reason="test")
        assert result["archived"] is True

    def test_archive_not_found(self, tmp_storage, default_config):
        mgr = FleetInventoryManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            archive_inventory_item(mgr, "nonexistent")

    def test_restore(self, tmp_storage, default_config):
        mgr = FleetInventoryManager(tmp_storage, default_config)
        item = mgr.create({"acquisition_date": "v", "asset_tag": "v", "asset_type": "v", "description": "v"})
        archive_inventory_item(mgr, item["id"])
        result = restore_inventory_item(mgr, item["id"])
        assert result["archived"] is False

    def test_restore_not_archived(self, tmp_storage, default_config):
        mgr = FleetInventoryManager(tmp_storage, default_config)
        item = mgr.create({"acquisition_date": "v", "asset_tag": "v", "asset_type": "v", "description": "v"})
        with pytest.raises(ValidationError):
            restore_inventory_item(mgr, item["id"])


class TestBulkUpdate:
    def test_bulk(self, tmp_storage, default_config):
        mgr = FleetInventoryManager(tmp_storage, default_config)
        item = mgr.create({"acquisition_date": "v", "asset_tag": "v", "asset_type": "v", "description": "v"})
        result = bulk_update_inventory_items(mgr, [{"id": item["id"], "data": {}}])
        assert len(result["updated"]) == 1


class TestSearch:
    def test_search(self, tmp_storage, default_config):
        mgr = FleetInventoryManager(tmp_storage, default_config)
        mgr.create({"acquisition_date": "v", "asset_tag": "v", "asset_type": "v", "description": "v"})
        result = search_inventory_items(mgr, {"acquisition_date": "v"})
        assert len(result) == 1


class TestDuplicates:
    def test_find(self, tmp_storage, default_config):
        mgr = FleetInventoryManager(tmp_storage, default_config)
        mgr.create({"acquisition_date": "same", "asset_tag": "same", "asset_type": "same", "description": "same"})
        mgr.create({"acquisition_date": "same", "asset_tag": "same", "asset_type": "same", "description": "same"})
        result = find_duplicate_inventory_items(mgr, "acquisition_date")
        assert len(result) >= 1


class TestExport:
    def test_json_export(self, tmp_storage, default_config):
        mgr = FleetInventoryManager(tmp_storage, default_config)
        mgr.create({"acquisition_date": "v", "asset_tag": "v", "asset_type": "v", "description": "v"})
        result = export_inventory_items_report(mgr, "json")
        assert "v" in result

    def test_summary_export(self, tmp_storage, default_config):
        mgr = FleetInventoryManager(tmp_storage, default_config)
        mgr.create({"acquisition_date": "v", "asset_tag": "v", "asset_type": "v", "description": "v"})
        result = export_inventory_items_report(mgr, "summary")
        assert "Total" in result

    def test_invalid_format(self, tmp_storage, default_config):
        mgr = FleetInventoryManager(tmp_storage, default_config)
        with pytest.raises(ValidationError):
            export_inventory_items_report(mgr, "xml")


class TestCleanup:
    def test_cleanup(self, tmp_storage, default_config):
        mgr = FleetInventoryManager(tmp_storage, default_config)
        mgr.create(
            {
                "acquisition_date": "v",
                "asset_tag": "v",
                "asset_type": "v",
                "description": "v",
                "purchase_date": "2020-01-01",
            }
        )
        result = cleanup_old_inventory_items(mgr, "2023-01-01")
        assert result["deleted"] == 1
