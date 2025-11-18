"""Tests for fuel management workflows."""

import pytest

from fleet_ops.exceptions import NotFoundError, ValidationError
from fleet_ops.fuel_management import FuelManagementManager
from fleet_ops.fuel_management_workflows import (
    archive_fuel_record,
    batch_create_fuel_records,
    bulk_update_fuel_records,
    cleanup_old_fuel_records,
    export_fuel_records_report,
    find_duplicate_fuel_records,
    restore_fuel_record,
    search_fuel_records,
)


class TestBatchCreate:
    def test_success(self, tmp_storage, default_config):
        mgr = FuelManagementManager(tmp_storage, default_config)
        items = [
            {"cost": "val0", "fuel_type": "val1", "quantity_liters": "val2", "vehicle_id": "val3"},
            {"cost": "val0b", "fuel_type": "val1b", "quantity_liters": "val2b", "vehicle_id": "val3b"},
        ]
        result = batch_create_fuel_records(mgr, items)
        assert len(result["created"]) == 2
        assert result["errors"] == []

    def test_partial_failure(self, tmp_storage, default_config):
        mgr = FuelManagementManager(tmp_storage, default_config)
        items = [{"cost": "val", "fuel_type": "val", "quantity_liters": "val", "vehicle_id": "val"}, {}]
        result = batch_create_fuel_records(mgr, items)
        assert len(result["created"]) == 1
        assert len(result["errors"]) == 1


class TestArchiveRestore:
    def test_archive(self, tmp_storage, default_config):
        mgr = FuelManagementManager(tmp_storage, default_config)
        item = mgr.create({"cost": "v", "fuel_type": "v", "quantity_liters": "v", "vehicle_id": "v"})
        result = archive_fuel_record(mgr, item["id"], reason="test")
        assert result["archived"] is True

    def test_archive_not_found(self, tmp_storage, default_config):
        mgr = FuelManagementManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            archive_fuel_record(mgr, "nonexistent")

    def test_restore(self, tmp_storage, default_config):
        mgr = FuelManagementManager(tmp_storage, default_config)
        item = mgr.create({"cost": "v", "fuel_type": "v", "quantity_liters": "v", "vehicle_id": "v"})
        archive_fuel_record(mgr, item["id"])
        result = restore_fuel_record(mgr, item["id"])
        assert result["archived"] is False

    def test_restore_not_archived(self, tmp_storage, default_config):
        mgr = FuelManagementManager(tmp_storage, default_config)
        item = mgr.create({"cost": "v", "fuel_type": "v", "quantity_liters": "v", "vehicle_id": "v"})
        with pytest.raises(ValidationError):
            restore_fuel_record(mgr, item["id"])


class TestBulkUpdate:
    def test_bulk(self, tmp_storage, default_config):
        mgr = FuelManagementManager(tmp_storage, default_config)
        item = mgr.create({"cost": "v", "fuel_type": "v", "quantity_liters": "v", "vehicle_id": "v"})
        result = bulk_update_fuel_records(mgr, [{"id": item["id"], "data": {}}])
        assert len(result["updated"]) == 1


class TestSearch:
    def test_search(self, tmp_storage, default_config):
        mgr = FuelManagementManager(tmp_storage, default_config)
        mgr.create({"cost": "v", "fuel_type": "v", "quantity_liters": "v", "vehicle_id": "v"})
        result = search_fuel_records(mgr, {"cost": "v"})
        assert len(result) == 1


class TestDuplicates:
    def test_find(self, tmp_storage, default_config):
        mgr = FuelManagementManager(tmp_storage, default_config)
        mgr.create({"cost": "same", "fuel_type": "same", "quantity_liters": "same", "vehicle_id": "same"})
        mgr.create({"cost": "same", "fuel_type": "same", "quantity_liters": "same", "vehicle_id": "same"})
        result = find_duplicate_fuel_records(mgr, "cost")
        assert len(result) >= 1


class TestExport:
    def test_json_export(self, tmp_storage, default_config):
        mgr = FuelManagementManager(tmp_storage, default_config)
        mgr.create({"cost": "v", "fuel_type": "v", "quantity_liters": "v", "vehicle_id": "v"})
        result = export_fuel_records_report(mgr, "json")
        assert "v" in result

    def test_summary_export(self, tmp_storage, default_config):
        mgr = FuelManagementManager(tmp_storage, default_config)
        mgr.create({"cost": "v", "fuel_type": "v", "quantity_liters": "v", "vehicle_id": "v"})
        result = export_fuel_records_report(mgr, "summary")
        assert "Total" in result

    def test_invalid_format(self, tmp_storage, default_config):
        mgr = FuelManagementManager(tmp_storage, default_config)
        with pytest.raises(ValidationError):
            export_fuel_records_report(mgr, "xml")


class TestCleanup:
    def test_cleanup(self, tmp_storage, default_config):
        mgr = FuelManagementManager(tmp_storage, default_config)
        mgr.create(
            {"cost": "v", "fuel_type": "v", "quantity_liters": "v", "vehicle_id": "v", "fill_date": "2020-01-01"}
        )
        result = cleanup_old_fuel_records(mgr, "2023-01-01")
        assert result["deleted"] == 1
