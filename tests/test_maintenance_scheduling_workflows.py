"""Tests for maintenance scheduling workflows."""

import pytest

from fleet_ops.exceptions import NotFoundError, ValidationError
from fleet_ops.maintenance_scheduling import MaintenanceSchedulingManager
from fleet_ops.maintenance_scheduling_workflows import (
    archive_maintenance,
    batch_create_maintenance_records,
    bulk_update_maintenance_records,
    cleanup_old_maintenance_records,
    export_maintenance_records_report,
    find_duplicate_maintenance_records,
    restore_maintenance,
    search_maintenance_records,
)


class TestBatchCreate:
    def test_success(self, tmp_storage, default_config):
        mgr = MaintenanceSchedulingManager(tmp_storage, default_config)
        items = [
            {"maintenance_type": "val0", "priority": "val1", "scheduled_date": "val2", "vehicle_id": "val3"},
            {"maintenance_type": "val0b", "priority": "val1b", "scheduled_date": "val2b", "vehicle_id": "val3b"},
        ]
        result = batch_create_maintenance_records(mgr, items)
        assert len(result["created"]) == 2
        assert result["errors"] == []

    def test_partial_failure(self, tmp_storage, default_config):
        mgr = MaintenanceSchedulingManager(tmp_storage, default_config)
        items = [{"maintenance_type": "val", "priority": "val", "scheduled_date": "val", "vehicle_id": "val"}, {}]
        result = batch_create_maintenance_records(mgr, items)
        assert len(result["created"]) == 1
        assert len(result["errors"]) == 1


class TestArchiveRestore:
    def test_archive(self, tmp_storage, default_config):
        mgr = MaintenanceSchedulingManager(tmp_storage, default_config)
        item = mgr.create({"maintenance_type": "v", "priority": "v", "scheduled_date": "v", "vehicle_id": "v"})
        result = archive_maintenance(mgr, item["id"], reason="test")
        assert result["archived"] is True

    def test_archive_not_found(self, tmp_storage, default_config):
        mgr = MaintenanceSchedulingManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            archive_maintenance(mgr, "nonexistent")

    def test_restore(self, tmp_storage, default_config):
        mgr = MaintenanceSchedulingManager(tmp_storage, default_config)
        item = mgr.create({"maintenance_type": "v", "priority": "v", "scheduled_date": "v", "vehicle_id": "v"})
        archive_maintenance(mgr, item["id"])
        result = restore_maintenance(mgr, item["id"])
        assert result["archived"] is False

    def test_restore_not_archived(self, tmp_storage, default_config):
        mgr = MaintenanceSchedulingManager(tmp_storage, default_config)
        item = mgr.create({"maintenance_type": "v", "priority": "v", "scheduled_date": "v", "vehicle_id": "v"})
        with pytest.raises(ValidationError):
            restore_maintenance(mgr, item["id"])


class TestBulkUpdate:
    def test_bulk(self, tmp_storage, default_config):
        mgr = MaintenanceSchedulingManager(tmp_storage, default_config)
        item = mgr.create({"maintenance_type": "v", "priority": "v", "scheduled_date": "v", "vehicle_id": "v"})
        result = bulk_update_maintenance_records(mgr, [{"id": item["id"], "data": {}}])
        assert len(result["updated"]) == 1


class TestSearch:
    def test_search(self, tmp_storage, default_config):
        mgr = MaintenanceSchedulingManager(tmp_storage, default_config)
        mgr.create({"maintenance_type": "v", "priority": "v", "scheduled_date": "v", "vehicle_id": "v"})
        result = search_maintenance_records(mgr, {"maintenance_type": "v"})
        assert len(result) == 1


class TestDuplicates:
    def test_find(self, tmp_storage, default_config):
        mgr = MaintenanceSchedulingManager(tmp_storage, default_config)
        mgr.create({"maintenance_type": "same", "priority": "same", "scheduled_date": "same", "vehicle_id": "same"})
        mgr.create({"maintenance_type": "same", "priority": "same", "scheduled_date": "same", "vehicle_id": "same"})
        result = find_duplicate_maintenance_records(mgr, "maintenance_type")
        assert len(result) >= 1


class TestExport:
    def test_json_export(self, tmp_storage, default_config):
        mgr = MaintenanceSchedulingManager(tmp_storage, default_config)
        mgr.create({"maintenance_type": "v", "priority": "v", "scheduled_date": "v", "vehicle_id": "v"})
        result = export_maintenance_records_report(mgr, "json")
        assert "v" in result

    def test_summary_export(self, tmp_storage, default_config):
        mgr = MaintenanceSchedulingManager(tmp_storage, default_config)
        mgr.create({"maintenance_type": "v", "priority": "v", "scheduled_date": "v", "vehicle_id": "v"})
        result = export_maintenance_records_report(mgr, "summary")
        assert "Total" in result

    def test_invalid_format(self, tmp_storage, default_config):
        mgr = MaintenanceSchedulingManager(tmp_storage, default_config)
        with pytest.raises(ValidationError):
            export_maintenance_records_report(mgr, "xml")


class TestCleanup:
    def test_cleanup(self, tmp_storage, default_config):
        mgr = MaintenanceSchedulingManager(tmp_storage, default_config)
        mgr.create({"maintenance_type": "v", "priority": "v", "scheduled_date": "2020-01-01", "vehicle_id": "v"})
        result = cleanup_old_maintenance_records(mgr, "2023-01-01")
        assert result["deleted"] == 1
