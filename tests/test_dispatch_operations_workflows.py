"""Tests for dispatch operations workflows."""

import pytest

from fleet_ops.dispatch_operations import DispatchOperationsManager
from fleet_ops.dispatch_operations_workflows import (
    archive_dispatch,
    batch_create_dispatches,
    bulk_update_dispatches,
    cleanup_old_dispatches,
    export_dispatches_report,
    find_duplicate_dispatches,
    restore_dispatch,
    search_dispatches,
)
from fleet_ops.exceptions import NotFoundError, ValidationError


class TestBatchCreate:
    def test_success(self, tmp_storage, default_config):
        mgr = DispatchOperationsManager(tmp_storage, default_config)
        items = [
            {"destination": "val0", "driver_id": "val1", "order_number": "val2", "vehicle_id": "val3"},
            {"destination": "val0b", "driver_id": "val1b", "order_number": "val2b", "vehicle_id": "val3b"},
        ]
        result = batch_create_dispatches(mgr, items)
        assert len(result["created"]) == 2
        assert result["errors"] == []

    def test_partial_failure(self, tmp_storage, default_config):
        mgr = DispatchOperationsManager(tmp_storage, default_config)
        items = [{"destination": "val", "driver_id": "val", "order_number": "val", "vehicle_id": "val"}, {}]
        result = batch_create_dispatches(mgr, items)
        assert len(result["created"]) == 1
        assert len(result["errors"]) == 1


class TestArchiveRestore:
    def test_archive(self, tmp_storage, default_config):
        mgr = DispatchOperationsManager(tmp_storage, default_config)
        item = mgr.create({"destination": "v", "driver_id": "v", "order_number": "v", "vehicle_id": "v"})
        result = archive_dispatch(mgr, item["id"], reason="test")
        assert result["archived"] is True

    def test_archive_not_found(self, tmp_storage, default_config):
        mgr = DispatchOperationsManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            archive_dispatch(mgr, "nonexistent")

    def test_restore(self, tmp_storage, default_config):
        mgr = DispatchOperationsManager(tmp_storage, default_config)
        item = mgr.create({"destination": "v", "driver_id": "v", "order_number": "v", "vehicle_id": "v"})
        archive_dispatch(mgr, item["id"])
        result = restore_dispatch(mgr, item["id"])
        assert result["archived"] is False

    def test_restore_not_archived(self, tmp_storage, default_config):
        mgr = DispatchOperationsManager(tmp_storage, default_config)
        item = mgr.create({"destination": "v", "driver_id": "v", "order_number": "v", "vehicle_id": "v"})
        with pytest.raises(ValidationError):
            restore_dispatch(mgr, item["id"])


class TestBulkUpdate:
    def test_bulk(self, tmp_storage, default_config):
        mgr = DispatchOperationsManager(tmp_storage, default_config)
        item = mgr.create({"destination": "v", "driver_id": "v", "order_number": "v", "vehicle_id": "v"})
        result = bulk_update_dispatches(mgr, [{"id": item["id"], "data": {}}])
        assert len(result["updated"]) == 1


class TestSearch:
    def test_search(self, tmp_storage, default_config):
        mgr = DispatchOperationsManager(tmp_storage, default_config)
        mgr.create({"destination": "v", "driver_id": "v", "order_number": "v", "vehicle_id": "v"})
        result = search_dispatches(mgr, {"destination": "v"})
        assert len(result) == 1


class TestDuplicates:
    def test_find(self, tmp_storage, default_config):
        mgr = DispatchOperationsManager(tmp_storage, default_config)
        mgr.create({"destination": "same", "driver_id": "same", "order_number": "same", "vehicle_id": "same"})
        mgr.create({"destination": "same", "driver_id": "same", "order_number": "same", "vehicle_id": "same"})
        result = find_duplicate_dispatches(mgr, "destination")
        assert len(result) >= 1


class TestExport:
    def test_json_export(self, tmp_storage, default_config):
        mgr = DispatchOperationsManager(tmp_storage, default_config)
        mgr.create({"destination": "v", "driver_id": "v", "order_number": "v", "vehicle_id": "v"})
        result = export_dispatches_report(mgr, "json")
        assert "v" in result

    def test_summary_export(self, tmp_storage, default_config):
        mgr = DispatchOperationsManager(tmp_storage, default_config)
        mgr.create({"destination": "v", "driver_id": "v", "order_number": "v", "vehicle_id": "v"})
        result = export_dispatches_report(mgr, "summary")
        assert "Total" in result

    def test_invalid_format(self, tmp_storage, default_config):
        mgr = DispatchOperationsManager(tmp_storage, default_config)
        with pytest.raises(ValidationError):
            export_dispatches_report(mgr, "xml")


class TestCleanup:
    def test_cleanup(self, tmp_storage, default_config):
        mgr = DispatchOperationsManager(tmp_storage, default_config)
        mgr.create(
            {
                "destination": "v",
                "driver_id": "v",
                "order_number": "v",
                "vehicle_id": "v",
                "dispatch_date": "2020-01-01",
            }
        )
        result = cleanup_old_dispatches(mgr, "2023-01-01")
        assert result["deleted"] == 1
