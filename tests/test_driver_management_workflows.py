"""Tests for driver management workflows."""

import pytest

from fleet_ops.driver_management import DriverManagementManager
from fleet_ops.driver_management_workflows import (
    archive_driver,
    batch_create_drivers,
    bulk_update_drivers,
    cleanup_old_drivers,
    export_drivers_report,
    find_duplicate_drivers,
    restore_driver,
    search_drivers,
)
from fleet_ops.exceptions import NotFoundError, ValidationError


class TestBatchCreate:
    def test_success(self, tmp_storage, default_config):
        mgr = DriverManagementManager(tmp_storage, default_config)
        items = [
            {"license_number": "val0", "license_type": "val1", "name": "val2", "phone": "val3"},
            {"license_number": "val0b", "license_type": "val1b", "name": "val2b", "phone": "val3b"},
        ]
        result = batch_create_drivers(mgr, items)
        assert len(result["created"]) == 2
        assert result["errors"] == []

    def test_partial_failure(self, tmp_storage, default_config):
        mgr = DriverManagementManager(tmp_storage, default_config)
        items = [{"license_number": "val", "license_type": "val", "name": "val", "phone": "val"}, {}]
        result = batch_create_drivers(mgr, items)
        assert len(result["created"]) == 1
        assert len(result["errors"]) == 1


class TestArchiveRestore:
    def test_archive(self, tmp_storage, default_config):
        mgr = DriverManagementManager(tmp_storage, default_config)
        item = mgr.create({"license_number": "v", "license_type": "v", "name": "v", "phone": "v"})
        result = archive_driver(mgr, item["id"], reason="test")
        assert result["archived"] is True

    def test_archive_not_found(self, tmp_storage, default_config):
        mgr = DriverManagementManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            archive_driver(mgr, "nonexistent")

    def test_restore(self, tmp_storage, default_config):
        mgr = DriverManagementManager(tmp_storage, default_config)
        item = mgr.create({"license_number": "v", "license_type": "v", "name": "v", "phone": "v"})
        archive_driver(mgr, item["id"])
        result = restore_driver(mgr, item["id"])
        assert result["archived"] is False

    def test_restore_not_archived(self, tmp_storage, default_config):
        mgr = DriverManagementManager(tmp_storage, default_config)
        item = mgr.create({"license_number": "v", "license_type": "v", "name": "v", "phone": "v"})
        with pytest.raises(ValidationError):
            restore_driver(mgr, item["id"])


class TestBulkUpdate:
    def test_bulk(self, tmp_storage, default_config):
        mgr = DriverManagementManager(tmp_storage, default_config)
        item = mgr.create({"license_number": "v", "license_type": "v", "name": "v", "phone": "v"})
        result = bulk_update_drivers(mgr, [{"id": item["id"], "data": {}}])
        assert len(result["updated"]) == 1


class TestSearch:
    def test_search(self, tmp_storage, default_config):
        mgr = DriverManagementManager(tmp_storage, default_config)
        mgr.create({"license_number": "v", "license_type": "v", "name": "v", "phone": "v"})
        result = search_drivers(mgr, {"license_number": "v"})
        assert len(result) == 1


class TestDuplicates:
    def test_find(self, tmp_storage, default_config):
        mgr = DriverManagementManager(tmp_storage, default_config)
        mgr.create({"license_number": "same", "license_type": "same", "name": "same", "phone": "same"})
        mgr.create({"license_number": "same", "license_type": "same", "name": "same", "phone": "same"})
        result = find_duplicate_drivers(mgr, "license_number")
        assert len(result) >= 1


class TestExport:
    def test_json_export(self, tmp_storage, default_config):
        mgr = DriverManagementManager(tmp_storage, default_config)
        mgr.create({"license_number": "v", "license_type": "v", "name": "v", "phone": "v"})
        result = export_drivers_report(mgr, "json")
        assert "v" in result

    def test_summary_export(self, tmp_storage, default_config):
        mgr = DriverManagementManager(tmp_storage, default_config)
        mgr.create({"license_number": "v", "license_type": "v", "name": "v", "phone": "v"})
        result = export_drivers_report(mgr, "summary")
        assert "Total" in result

    def test_invalid_format(self, tmp_storage, default_config):
        mgr = DriverManagementManager(tmp_storage, default_config)
        with pytest.raises(ValidationError):
            export_drivers_report(mgr, "xml")


class TestCleanup:
    def test_cleanup(self, tmp_storage, default_config):
        mgr = DriverManagementManager(tmp_storage, default_config)
        mgr.create({"license_number": "v", "license_type": "v", "name": "v", "phone": "v", "hire_date": "2020-01-01"})
        result = cleanup_old_drivers(mgr, "2023-01-01")
        assert result["deleted"] == 1
