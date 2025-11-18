"""Tests for cargo management workflows."""

import pytest

from fleet_ops.cargo_management import CargoManagementManager
from fleet_ops.cargo_management_workflows import (
    archive_cargo,
    batch_create_cargo_items,
    bulk_update_cargo_items,
    cleanup_old_cargo_items,
    export_cargo_items_report,
    find_duplicate_cargo_items,
    restore_cargo,
    search_cargo_items,
)
from fleet_ops.exceptions import NotFoundError, ValidationError


class TestBatchCreate:
    def test_success(self, tmp_storage, default_config):
        mgr = CargoManagementManager(tmp_storage, default_config)
        items = [
            {"cargo_id_code": "val0", "classification": "val1", "description": "val2", "weight_kg": "val3"},
            {"cargo_id_code": "val0b", "classification": "val1b", "description": "val2b", "weight_kg": "val3b"},
        ]
        result = batch_create_cargo_items(mgr, items)
        assert len(result["created"]) == 2
        assert result["errors"] == []

    def test_partial_failure(self, tmp_storage, default_config):
        mgr = CargoManagementManager(tmp_storage, default_config)
        items = [{"cargo_id_code": "val", "classification": "val", "description": "val", "weight_kg": "val"}, {}]
        result = batch_create_cargo_items(mgr, items)
        assert len(result["created"]) == 1
        assert len(result["errors"]) == 1


class TestArchiveRestore:
    def test_archive(self, tmp_storage, default_config):
        mgr = CargoManagementManager(tmp_storage, default_config)
        item = mgr.create({"cargo_id_code": "v", "classification": "v", "description": "v", "weight_kg": "v"})
        result = archive_cargo(mgr, item["id"], reason="test")
        assert result["archived"] is True

    def test_archive_not_found(self, tmp_storage, default_config):
        mgr = CargoManagementManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            archive_cargo(mgr, "nonexistent")

    def test_restore(self, tmp_storage, default_config):
        mgr = CargoManagementManager(tmp_storage, default_config)
        item = mgr.create({"cargo_id_code": "v", "classification": "v", "description": "v", "weight_kg": "v"})
        archive_cargo(mgr, item["id"])
        result = restore_cargo(mgr, item["id"])
        assert result["archived"] is False

    def test_restore_not_archived(self, tmp_storage, default_config):
        mgr = CargoManagementManager(tmp_storage, default_config)
        item = mgr.create({"cargo_id_code": "v", "classification": "v", "description": "v", "weight_kg": "v"})
        with pytest.raises(ValidationError):
            restore_cargo(mgr, item["id"])


class TestBulkUpdate:
    def test_bulk(self, tmp_storage, default_config):
        mgr = CargoManagementManager(tmp_storage, default_config)
        item = mgr.create({"cargo_id_code": "v", "classification": "v", "description": "v", "weight_kg": "v"})
        result = bulk_update_cargo_items(mgr, [{"id": item["id"], "data": {}}])
        assert len(result["updated"]) == 1


class TestSearch:
    def test_search(self, tmp_storage, default_config):
        mgr = CargoManagementManager(tmp_storage, default_config)
        mgr.create({"cargo_id_code": "v", "classification": "v", "description": "v", "weight_kg": "v"})
        result = search_cargo_items(mgr, {"cargo_id_code": "v"})
        assert len(result) == 1


class TestDuplicates:
    def test_find(self, tmp_storage, default_config):
        mgr = CargoManagementManager(tmp_storage, default_config)
        mgr.create({"cargo_id_code": "same", "classification": "same", "description": "same", "weight_kg": "same"})
        mgr.create({"cargo_id_code": "same", "classification": "same", "description": "same", "weight_kg": "same"})
        result = find_duplicate_cargo_items(mgr, "cargo_id_code")
        assert len(result) >= 1


class TestExport:
    def test_json_export(self, tmp_storage, default_config):
        mgr = CargoManagementManager(tmp_storage, default_config)
        mgr.create({"cargo_id_code": "v", "classification": "v", "description": "v", "weight_kg": "v"})
        result = export_cargo_items_report(mgr, "json")
        assert "v" in result

    def test_summary_export(self, tmp_storage, default_config):
        mgr = CargoManagementManager(tmp_storage, default_config)
        mgr.create({"cargo_id_code": "v", "classification": "v", "description": "v", "weight_kg": "v"})
        result = export_cargo_items_report(mgr, "summary")
        assert "Total" in result

    def test_invalid_format(self, tmp_storage, default_config):
        mgr = CargoManagementManager(tmp_storage, default_config)
        with pytest.raises(ValidationError):
            export_cargo_items_report(mgr, "xml")


class TestCleanup:
    def test_cleanup(self, tmp_storage, default_config):
        mgr = CargoManagementManager(tmp_storage, default_config)
        mgr.create(
            {
                "cargo_id_code": "v",
                "classification": "v",
                "description": "v",
                "weight_kg": "v",
                "received_date": "2020-01-01",
            }
        )
        result = cleanup_old_cargo_items(mgr, "2023-01-01")
        assert result["deleted"] == 1
