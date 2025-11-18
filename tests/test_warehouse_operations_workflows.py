"""Tests for warehouse operations workflows."""

import pytest

from fleet_ops.exceptions import NotFoundError, ValidationError
from fleet_ops.warehouse_operations import WarehouseOperationsManager
from fleet_ops.warehouse_operations_workflows import (
    archive_warehouse_record,
    batch_create_warehouse_records,
    bulk_update_warehouse_records,
    cleanup_old_warehouse_records,
    export_warehouse_records_report,
    find_duplicate_warehouse_records,
    restore_warehouse_record,
    search_warehouse_records,
)


class TestBatchCreate:
    def test_success(self, tmp_storage, default_config):
        mgr = WarehouseOperationsManager(tmp_storage, default_config)
        items = [
            {"item_code": "val0", "item_name": "val1", "quantity": "val2", "warehouse_id": "val3"},
            {"item_code": "val0b", "item_name": "val1b", "quantity": "val2b", "warehouse_id": "val3b"},
        ]
        result = batch_create_warehouse_records(mgr, items)
        assert len(result["created"]) == 2
        assert result["errors"] == []

    def test_partial_failure(self, tmp_storage, default_config):
        mgr = WarehouseOperationsManager(tmp_storage, default_config)
        items = [{"item_code": "val", "item_name": "val", "quantity": "val", "warehouse_id": "val"}, {}]
        result = batch_create_warehouse_records(mgr, items)
        assert len(result["created"]) == 1
        assert len(result["errors"]) == 1


class TestArchiveRestore:
    def test_archive(self, tmp_storage, default_config):
        mgr = WarehouseOperationsManager(tmp_storage, default_config)
        item = mgr.create({"item_code": "v", "item_name": "v", "quantity": "v", "warehouse_id": "v"})
        result = archive_warehouse_record(mgr, item["id"], reason="test")
        assert result["archived"] is True

    def test_archive_not_found(self, tmp_storage, default_config):
        mgr = WarehouseOperationsManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            archive_warehouse_record(mgr, "nonexistent")

    def test_restore(self, tmp_storage, default_config):
        mgr = WarehouseOperationsManager(tmp_storage, default_config)
        item = mgr.create({"item_code": "v", "item_name": "v", "quantity": "v", "warehouse_id": "v"})
        archive_warehouse_record(mgr, item["id"])
        result = restore_warehouse_record(mgr, item["id"])
        assert result["archived"] is False

    def test_restore_not_archived(self, tmp_storage, default_config):
        mgr = WarehouseOperationsManager(tmp_storage, default_config)
        item = mgr.create({"item_code": "v", "item_name": "v", "quantity": "v", "warehouse_id": "v"})
        with pytest.raises(ValidationError):
            restore_warehouse_record(mgr, item["id"])


class TestBulkUpdate:
    def test_bulk(self, tmp_storage, default_config):
        mgr = WarehouseOperationsManager(tmp_storage, default_config)
        item = mgr.create({"item_code": "v", "item_name": "v", "quantity": "v", "warehouse_id": "v"})
        result = bulk_update_warehouse_records(mgr, [{"id": item["id"], "data": {}}])
        assert len(result["updated"]) == 1


class TestSearch:
    def test_search(self, tmp_storage, default_config):
        mgr = WarehouseOperationsManager(tmp_storage, default_config)
        mgr.create({"item_code": "v", "item_name": "v", "quantity": "v", "warehouse_id": "v"})
        result = search_warehouse_records(mgr, {"item_code": "v"})
        assert len(result) == 1


class TestDuplicates:
    def test_find(self, tmp_storage, default_config):
        mgr = WarehouseOperationsManager(tmp_storage, default_config)
        mgr.create({"item_code": "same", "item_name": "same", "quantity": "same", "warehouse_id": "same"})
        mgr.create({"item_code": "same", "item_name": "same", "quantity": "same", "warehouse_id": "same"})
        result = find_duplicate_warehouse_records(mgr, "item_code")
        assert len(result) >= 1


class TestExport:
    def test_json_export(self, tmp_storage, default_config):
        mgr = WarehouseOperationsManager(tmp_storage, default_config)
        mgr.create({"item_code": "v", "item_name": "v", "quantity": "v", "warehouse_id": "v"})
        result = export_warehouse_records_report(mgr, "json")
        assert "v" in result

    def test_summary_export(self, tmp_storage, default_config):
        mgr = WarehouseOperationsManager(tmp_storage, default_config)
        mgr.create({"item_code": "v", "item_name": "v", "quantity": "v", "warehouse_id": "v"})
        result = export_warehouse_records_report(mgr, "summary")
        assert "Total" in result

    def test_invalid_format(self, tmp_storage, default_config):
        mgr = WarehouseOperationsManager(tmp_storage, default_config)
        with pytest.raises(ValidationError):
            export_warehouse_records_report(mgr, "xml")


class TestCleanup:
    def test_cleanup(self, tmp_storage, default_config):
        mgr = WarehouseOperationsManager(tmp_storage, default_config)
        mgr.create(
            {"item_code": "v", "item_name": "v", "quantity": "v", "warehouse_id": "v", "last_audit_date": "2020-01-01"}
        )
        result = cleanup_old_warehouse_records(mgr, "2023-01-01")
        assert result["deleted"] == 1
