"""Tests for driver scheduling workflows."""

import pytest

from fleet_ops.driver_scheduling import DriverSchedulingManager
from fleet_ops.driver_scheduling_workflows import (
    archive_schedule,
    batch_create_schedules,
    bulk_update_schedules,
    cleanup_old_schedules,
    export_schedules_report,
    find_duplicate_schedules,
    restore_schedule,
    search_schedules,
)
from fleet_ops.exceptions import NotFoundError, ValidationError


class TestBatchCreate:
    def test_success(self, tmp_storage, default_config):
        mgr = DriverSchedulingManager(tmp_storage, default_config)
        items = [
            {"driver_id": "val0", "schedule_type": "val1", "shift_end": "val2", "shift_start": "val3"},
            {"driver_id": "val0b", "schedule_type": "val1b", "shift_end": "val2b", "shift_start": "val3b"},
        ]
        result = batch_create_schedules(mgr, items)
        assert len(result["created"]) == 2
        assert result["errors"] == []

    def test_partial_failure(self, tmp_storage, default_config):
        mgr = DriverSchedulingManager(tmp_storage, default_config)
        items = [{"driver_id": "val", "schedule_type": "val", "shift_end": "val", "shift_start": "val"}, {}]
        result = batch_create_schedules(mgr, items)
        assert len(result["created"]) == 1
        assert len(result["errors"]) == 1


class TestArchiveRestore:
    def test_archive(self, tmp_storage, default_config):
        mgr = DriverSchedulingManager(tmp_storage, default_config)
        item = mgr.create({"driver_id": "v", "schedule_type": "v", "shift_end": "v", "shift_start": "v"})
        result = archive_schedule(mgr, item["id"], reason="test")
        assert result["archived"] is True

    def test_archive_not_found(self, tmp_storage, default_config):
        mgr = DriverSchedulingManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            archive_schedule(mgr, "nonexistent")

    def test_restore(self, tmp_storage, default_config):
        mgr = DriverSchedulingManager(tmp_storage, default_config)
        item = mgr.create({"driver_id": "v", "schedule_type": "v", "shift_end": "v", "shift_start": "v"})
        archive_schedule(mgr, item["id"])
        result = restore_schedule(mgr, item["id"])
        assert result["archived"] is False

    def test_restore_not_archived(self, tmp_storage, default_config):
        mgr = DriverSchedulingManager(tmp_storage, default_config)
        item = mgr.create({"driver_id": "v", "schedule_type": "v", "shift_end": "v", "shift_start": "v"})
        with pytest.raises(ValidationError):
            restore_schedule(mgr, item["id"])


class TestBulkUpdate:
    def test_bulk(self, tmp_storage, default_config):
        mgr = DriverSchedulingManager(tmp_storage, default_config)
        item = mgr.create({"driver_id": "v", "schedule_type": "v", "shift_end": "v", "shift_start": "v"})
        result = bulk_update_schedules(mgr, [{"id": item["id"], "data": {}}])
        assert len(result["updated"]) == 1


class TestSearch:
    def test_search(self, tmp_storage, default_config):
        mgr = DriverSchedulingManager(tmp_storage, default_config)
        mgr.create({"driver_id": "v", "schedule_type": "v", "shift_end": "v", "shift_start": "v"})
        result = search_schedules(mgr, {"driver_id": "v"})
        assert len(result) == 1


class TestDuplicates:
    def test_find(self, tmp_storage, default_config):
        mgr = DriverSchedulingManager(tmp_storage, default_config)
        mgr.create({"driver_id": "same", "schedule_type": "same", "shift_end": "same", "shift_start": "same"})
        mgr.create({"driver_id": "same", "schedule_type": "same", "shift_end": "same", "shift_start": "same"})
        result = find_duplicate_schedules(mgr, "driver_id")
        assert len(result) >= 1


class TestExport:
    def test_json_export(self, tmp_storage, default_config):
        mgr = DriverSchedulingManager(tmp_storage, default_config)
        mgr.create({"driver_id": "v", "schedule_type": "v", "shift_end": "v", "shift_start": "v"})
        result = export_schedules_report(mgr, "json")
        assert "v" in result

    def test_summary_export(self, tmp_storage, default_config):
        mgr = DriverSchedulingManager(tmp_storage, default_config)
        mgr.create({"driver_id": "v", "schedule_type": "v", "shift_end": "v", "shift_start": "v"})
        result = export_schedules_report(mgr, "summary")
        assert "Total" in result

    def test_invalid_format(self, tmp_storage, default_config):
        mgr = DriverSchedulingManager(tmp_storage, default_config)
        with pytest.raises(ValidationError):
            export_schedules_report(mgr, "xml")


class TestCleanup:
    def test_cleanup(self, tmp_storage, default_config):
        mgr = DriverSchedulingManager(tmp_storage, default_config)
        mgr.create({"driver_id": "v", "schedule_type": "v", "shift_end": "v", "shift_start": "2020-01-01"})
        result = cleanup_old_schedules(mgr, "2023-01-01")
        assert result["deleted"] == 1
