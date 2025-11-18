"""Tests for tire management workflows."""

import pytest

from fleet_ops.exceptions import NotFoundError, ValidationError
from fleet_ops.tire_management import TireManagementManager
from fleet_ops.tire_management_workflows import (
    archive_tire,
    batch_create_tires,
    bulk_update_tires,
    cleanup_old_tires,
    export_tires_report,
    find_duplicate_tires,
    restore_tire,
    search_tires,
)


class TestBatchCreate:
    def test_success(self, tmp_storage, default_config):
        mgr = TireManagementManager(tmp_storage, default_config)
        items = [
            {"brand": "val0", "serial_number": "val1", "size": "val2", "vehicle_id": "val3"},
            {"brand": "val0b", "serial_number": "val1b", "size": "val2b", "vehicle_id": "val3b"},
        ]
        result = batch_create_tires(mgr, items)
        assert len(result["created"]) == 2
        assert result["errors"] == []

    def test_partial_failure(self, tmp_storage, default_config):
        mgr = TireManagementManager(tmp_storage, default_config)
        items = [{"brand": "val", "serial_number": "val", "size": "val", "vehicle_id": "val"}, {}]
        result = batch_create_tires(mgr, items)
        assert len(result["created"]) == 1
        assert len(result["errors"]) == 1


class TestArchiveRestore:
    def test_archive(self, tmp_storage, default_config):
        mgr = TireManagementManager(tmp_storage, default_config)
        item = mgr.create({"brand": "v", "serial_number": "v", "size": "v", "vehicle_id": "v"})
        result = archive_tire(mgr, item["id"], reason="test")
        assert result["archived"] is True

    def test_archive_not_found(self, tmp_storage, default_config):
        mgr = TireManagementManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            archive_tire(mgr, "nonexistent")

    def test_restore(self, tmp_storage, default_config):
        mgr = TireManagementManager(tmp_storage, default_config)
        item = mgr.create({"brand": "v", "serial_number": "v", "size": "v", "vehicle_id": "v"})
        archive_tire(mgr, item["id"])
        result = restore_tire(mgr, item["id"])
        assert result["archived"] is False

    def test_restore_not_archived(self, tmp_storage, default_config):
        mgr = TireManagementManager(tmp_storage, default_config)
        item = mgr.create({"brand": "v", "serial_number": "v", "size": "v", "vehicle_id": "v"})
        with pytest.raises(ValidationError):
            restore_tire(mgr, item["id"])


class TestBulkUpdate:
    def test_bulk(self, tmp_storage, default_config):
        mgr = TireManagementManager(tmp_storage, default_config)
        item = mgr.create({"brand": "v", "serial_number": "v", "size": "v", "vehicle_id": "v"})
        result = bulk_update_tires(mgr, [{"id": item["id"], "data": {}}])
        assert len(result["updated"]) == 1


class TestSearch:
    def test_search(self, tmp_storage, default_config):
        mgr = TireManagementManager(tmp_storage, default_config)
        mgr.create({"brand": "v", "serial_number": "v", "size": "v", "vehicle_id": "v"})
        result = search_tires(mgr, {"brand": "v"})
        assert len(result) == 1


class TestDuplicates:
    def test_find(self, tmp_storage, default_config):
        mgr = TireManagementManager(tmp_storage, default_config)
        mgr.create({"brand": "same", "serial_number": "same", "size": "same", "vehicle_id": "same"})
        mgr.create({"brand": "same", "serial_number": "same", "size": "same", "vehicle_id": "same"})
        result = find_duplicate_tires(mgr, "brand")
        assert len(result) >= 1


class TestExport:
    def test_json_export(self, tmp_storage, default_config):
        mgr = TireManagementManager(tmp_storage, default_config)
        mgr.create({"brand": "v", "serial_number": "v", "size": "v", "vehicle_id": "v"})
        result = export_tires_report(mgr, "json")
        assert "v" in result

    def test_summary_export(self, tmp_storage, default_config):
        mgr = TireManagementManager(tmp_storage, default_config)
        mgr.create({"brand": "v", "serial_number": "v", "size": "v", "vehicle_id": "v"})
        result = export_tires_report(mgr, "summary")
        assert "Total" in result

    def test_invalid_format(self, tmp_storage, default_config):
        mgr = TireManagementManager(tmp_storage, default_config)
        with pytest.raises(ValidationError):
            export_tires_report(mgr, "xml")


class TestCleanup:
    def test_cleanup(self, tmp_storage, default_config):
        mgr = TireManagementManager(tmp_storage, default_config)
        mgr.create({"brand": "v", "serial_number": "v", "size": "v", "vehicle_id": "v", "installed_date": "2020-01-01"})
        result = cleanup_old_tires(mgr, "2023-01-01")
        assert result["deleted"] == 1
