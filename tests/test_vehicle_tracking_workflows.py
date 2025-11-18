"""Tests for vehicle tracking workflows."""

import pytest

from fleet_ops.exceptions import NotFoundError, ValidationError
from fleet_ops.vehicle_tracking import VehicleTrackingManager
from fleet_ops.vehicle_tracking_workflows import (
    archive_vehicle,
    batch_create_vehicles,
    bulk_update_vehicles,
    cleanup_old_vehicles,
    export_vehicles_report,
    find_duplicate_vehicles,
    restore_vehicle,
    search_vehicles,
)


class TestBatchCreate:
    def test_success(self, tmp_storage, default_config):
        mgr = VehicleTrackingManager(tmp_storage, default_config)
        items = [
            {"make": "val0", "model": "val1", "plate_number": "val2", "vehicle_type": "val3"},
            {"make": "val0b", "model": "val1b", "plate_number": "val2b", "vehicle_type": "val3b"},
        ]
        result = batch_create_vehicles(mgr, items)
        assert len(result["created"]) == 2
        assert result["errors"] == []

    def test_partial_failure(self, tmp_storage, default_config):
        mgr = VehicleTrackingManager(tmp_storage, default_config)
        items = [{"make": "val", "model": "val", "plate_number": "val", "vehicle_type": "val"}, {}]
        result = batch_create_vehicles(mgr, items)
        assert len(result["created"]) == 1
        assert len(result["errors"]) == 1


class TestArchiveRestore:
    def test_archive(self, tmp_storage, default_config):
        mgr = VehicleTrackingManager(tmp_storage, default_config)
        item = mgr.create({"make": "v", "model": "v", "plate_number": "v", "vehicle_type": "v"})
        result = archive_vehicle(mgr, item["id"], reason="test")
        assert result["archived"] is True

    def test_archive_not_found(self, tmp_storage, default_config):
        mgr = VehicleTrackingManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            archive_vehicle(mgr, "nonexistent")

    def test_restore(self, tmp_storage, default_config):
        mgr = VehicleTrackingManager(tmp_storage, default_config)
        item = mgr.create({"make": "v", "model": "v", "plate_number": "v", "vehicle_type": "v"})
        archive_vehicle(mgr, item["id"])
        result = restore_vehicle(mgr, item["id"])
        assert result["archived"] is False

    def test_restore_not_archived(self, tmp_storage, default_config):
        mgr = VehicleTrackingManager(tmp_storage, default_config)
        item = mgr.create({"make": "v", "model": "v", "plate_number": "v", "vehicle_type": "v"})
        with pytest.raises(ValidationError):
            restore_vehicle(mgr, item["id"])


class TestBulkUpdate:
    def test_bulk(self, tmp_storage, default_config):
        mgr = VehicleTrackingManager(tmp_storage, default_config)
        item = mgr.create({"make": "v", "model": "v", "plate_number": "v", "vehicle_type": "v"})
        result = bulk_update_vehicles(mgr, [{"id": item["id"], "data": {}}])
        assert len(result["updated"]) == 1


class TestSearch:
    def test_search(self, tmp_storage, default_config):
        mgr = VehicleTrackingManager(tmp_storage, default_config)
        mgr.create({"make": "v", "model": "v", "plate_number": "v", "vehicle_type": "v"})
        result = search_vehicles(mgr, {"make": "v"})
        assert len(result) == 1


class TestDuplicates:
    def test_find(self, tmp_storage, default_config):
        mgr = VehicleTrackingManager(tmp_storage, default_config)
        mgr.create({"make": "same", "model": "same", "plate_number": "same", "vehicle_type": "same"})
        mgr.create({"make": "same", "model": "same", "plate_number": "same", "vehicle_type": "same"})
        result = find_duplicate_vehicles(mgr, "make")
        assert len(result) >= 1


class TestExport:
    def test_json_export(self, tmp_storage, default_config):
        mgr = VehicleTrackingManager(tmp_storage, default_config)
        mgr.create({"make": "v", "model": "v", "plate_number": "v", "vehicle_type": "v"})
        result = export_vehicles_report(mgr, "json")
        assert "v" in result

    def test_summary_export(self, tmp_storage, default_config):
        mgr = VehicleTrackingManager(tmp_storage, default_config)
        mgr.create({"make": "v", "model": "v", "plate_number": "v", "vehicle_type": "v"})
        result = export_vehicles_report(mgr, "summary")
        assert "Total" in result

    def test_invalid_format(self, tmp_storage, default_config):
        mgr = VehicleTrackingManager(tmp_storage, default_config)
        with pytest.raises(ValidationError):
            export_vehicles_report(mgr, "xml")


class TestCleanup:
    def test_cleanup(self, tmp_storage, default_config):
        mgr = VehicleTrackingManager(tmp_storage, default_config)
        mgr.create(
            {"make": "v", "model": "v", "plate_number": "v", "vehicle_type": "v", "registration_date": "2020-01-01"}
        )
        result = cleanup_old_vehicles(mgr, "2023-01-01")
        assert result["deleted"] == 1
