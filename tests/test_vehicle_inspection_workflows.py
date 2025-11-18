"""Tests for vehicle inspection workflows."""

import pytest

from fleet_ops.exceptions import NotFoundError, ValidationError
from fleet_ops.vehicle_inspection import VehicleInspectionManager
from fleet_ops.vehicle_inspection_workflows import (
    archive_inspection,
    batch_create_inspections,
    bulk_update_inspections,
    cleanup_old_inspections,
    export_inspections_report,
    find_duplicate_inspections,
    restore_inspection,
    search_inspections,
)


class TestBatchCreate:
    def test_success(self, tmp_storage, default_config):
        mgr = VehicleInspectionManager(tmp_storage, default_config)
        items = [
            {"inspection_date": "val0", "inspection_type": "val1", "inspector": "val2", "vehicle_id": "val3"},
            {"inspection_date": "val0b", "inspection_type": "val1b", "inspector": "val2b", "vehicle_id": "val3b"},
        ]
        result = batch_create_inspections(mgr, items)
        assert len(result["created"]) == 2
        assert result["errors"] == []

    def test_partial_failure(self, tmp_storage, default_config):
        mgr = VehicleInspectionManager(tmp_storage, default_config)
        items = [{"inspection_date": "val", "inspection_type": "val", "inspector": "val", "vehicle_id": "val"}, {}]
        result = batch_create_inspections(mgr, items)
        assert len(result["created"]) == 1
        assert len(result["errors"]) == 1


class TestArchiveRestore:
    def test_archive(self, tmp_storage, default_config):
        mgr = VehicleInspectionManager(tmp_storage, default_config)
        item = mgr.create({"inspection_date": "v", "inspection_type": "v", "inspector": "v", "vehicle_id": "v"})
        result = archive_inspection(mgr, item["id"], reason="test")
        assert result["archived"] is True

    def test_archive_not_found(self, tmp_storage, default_config):
        mgr = VehicleInspectionManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            archive_inspection(mgr, "nonexistent")

    def test_restore(self, tmp_storage, default_config):
        mgr = VehicleInspectionManager(tmp_storage, default_config)
        item = mgr.create({"inspection_date": "v", "inspection_type": "v", "inspector": "v", "vehicle_id": "v"})
        archive_inspection(mgr, item["id"])
        result = restore_inspection(mgr, item["id"])
        assert result["archived"] is False

    def test_restore_not_archived(self, tmp_storage, default_config):
        mgr = VehicleInspectionManager(tmp_storage, default_config)
        item = mgr.create({"inspection_date": "v", "inspection_type": "v", "inspector": "v", "vehicle_id": "v"})
        with pytest.raises(ValidationError):
            restore_inspection(mgr, item["id"])


class TestBulkUpdate:
    def test_bulk(self, tmp_storage, default_config):
        mgr = VehicleInspectionManager(tmp_storage, default_config)
        item = mgr.create({"inspection_date": "v", "inspection_type": "v", "inspector": "v", "vehicle_id": "v"})
        result = bulk_update_inspections(mgr, [{"id": item["id"], "data": {}}])
        assert len(result["updated"]) == 1


class TestSearch:
    def test_search(self, tmp_storage, default_config):
        mgr = VehicleInspectionManager(tmp_storage, default_config)
        mgr.create({"inspection_date": "v", "inspection_type": "v", "inspector": "v", "vehicle_id": "v"})
        result = search_inspections(mgr, {"inspection_date": "v"})
        assert len(result) == 1


class TestDuplicates:
    def test_find(self, tmp_storage, default_config):
        mgr = VehicleInspectionManager(tmp_storage, default_config)
        mgr.create({"inspection_date": "same", "inspection_type": "same", "inspector": "same", "vehicle_id": "same"})
        mgr.create({"inspection_date": "same", "inspection_type": "same", "inspector": "same", "vehicle_id": "same"})
        result = find_duplicate_inspections(mgr, "inspection_date")
        assert len(result) >= 1


class TestExport:
    def test_json_export(self, tmp_storage, default_config):
        mgr = VehicleInspectionManager(tmp_storage, default_config)
        mgr.create({"inspection_date": "v", "inspection_type": "v", "inspector": "v", "vehicle_id": "v"})
        result = export_inspections_report(mgr, "json")
        assert "v" in result

    def test_summary_export(self, tmp_storage, default_config):
        mgr = VehicleInspectionManager(tmp_storage, default_config)
        mgr.create({"inspection_date": "v", "inspection_type": "v", "inspector": "v", "vehicle_id": "v"})
        result = export_inspections_report(mgr, "summary")
        assert "Total" in result

    def test_invalid_format(self, tmp_storage, default_config):
        mgr = VehicleInspectionManager(tmp_storage, default_config)
        with pytest.raises(ValidationError):
            export_inspections_report(mgr, "xml")


class TestCleanup:
    def test_cleanup(self, tmp_storage, default_config):
        mgr = VehicleInspectionManager(tmp_storage, default_config)
        mgr.create({"inspection_date": "2020-01-01", "inspection_type": "v", "inspector": "v", "vehicle_id": "v"})
        result = cleanup_old_inspections(mgr, "2023-01-01")
        assert result["deleted"] == 1
