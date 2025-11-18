"""Tests for load management workflows."""

import pytest

from fleet_ops.exceptions import NotFoundError, ValidationError
from fleet_ops.load_management import LoadManagementManager
from fleet_ops.load_management_workflows import (
    archive_load,
    batch_create_loads,
    bulk_update_loads,
    cleanup_old_loads,
    export_loads_report,
    find_duplicate_loads,
    restore_load,
    search_loads,
)


class TestBatchCreate:
    def test_success(self, tmp_storage, default_config):
        mgr = LoadManagementManager(tmp_storage, default_config)
        items = [
            {"cargo_type": "val0", "load_number": "val1", "vehicle_id": "val2", "weight_kg": "val3"},
            {"cargo_type": "val0b", "load_number": "val1b", "vehicle_id": "val2b", "weight_kg": "val3b"},
        ]
        result = batch_create_loads(mgr, items)
        assert len(result["created"]) == 2
        assert result["errors"] == []

    def test_partial_failure(self, tmp_storage, default_config):
        mgr = LoadManagementManager(tmp_storage, default_config)
        items = [{"cargo_type": "val", "load_number": "val", "vehicle_id": "val", "weight_kg": "val"}, {}]
        result = batch_create_loads(mgr, items)
        assert len(result["created"]) == 1
        assert len(result["errors"]) == 1


class TestArchiveRestore:
    def test_archive(self, tmp_storage, default_config):
        mgr = LoadManagementManager(tmp_storage, default_config)
        item = mgr.create({"cargo_type": "v", "load_number": "v", "vehicle_id": "v", "weight_kg": "v"})
        result = archive_load(mgr, item["id"], reason="test")
        assert result["archived"] is True

    def test_archive_not_found(self, tmp_storage, default_config):
        mgr = LoadManagementManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            archive_load(mgr, "nonexistent")

    def test_restore(self, tmp_storage, default_config):
        mgr = LoadManagementManager(tmp_storage, default_config)
        item = mgr.create({"cargo_type": "v", "load_number": "v", "vehicle_id": "v", "weight_kg": "v"})
        archive_load(mgr, item["id"])
        result = restore_load(mgr, item["id"])
        assert result["archived"] is False

    def test_restore_not_archived(self, tmp_storage, default_config):
        mgr = LoadManagementManager(tmp_storage, default_config)
        item = mgr.create({"cargo_type": "v", "load_number": "v", "vehicle_id": "v", "weight_kg": "v"})
        with pytest.raises(ValidationError):
            restore_load(mgr, item["id"])


class TestBulkUpdate:
    def test_bulk(self, tmp_storage, default_config):
        mgr = LoadManagementManager(tmp_storage, default_config)
        item = mgr.create({"cargo_type": "v", "load_number": "v", "vehicle_id": "v", "weight_kg": "v"})
        result = bulk_update_loads(mgr, [{"id": item["id"], "data": {}}])
        assert len(result["updated"]) == 1


class TestSearch:
    def test_search(self, tmp_storage, default_config):
        mgr = LoadManagementManager(tmp_storage, default_config)
        mgr.create({"cargo_type": "v", "load_number": "v", "vehicle_id": "v", "weight_kg": "v"})
        result = search_loads(mgr, {"cargo_type": "v"})
        assert len(result) == 1


class TestDuplicates:
    def test_find(self, tmp_storage, default_config):
        mgr = LoadManagementManager(tmp_storage, default_config)
        mgr.create({"cargo_type": "same", "load_number": "same", "vehicle_id": "same", "weight_kg": "same"})
        mgr.create({"cargo_type": "same", "load_number": "same", "vehicle_id": "same", "weight_kg": "same"})
        result = find_duplicate_loads(mgr, "cargo_type")
        assert len(result) >= 1


class TestExport:
    def test_json_export(self, tmp_storage, default_config):
        mgr = LoadManagementManager(tmp_storage, default_config)
        mgr.create({"cargo_type": "v", "load_number": "v", "vehicle_id": "v", "weight_kg": "v"})
        result = export_loads_report(mgr, "json")
        assert "v" in result

    def test_summary_export(self, tmp_storage, default_config):
        mgr = LoadManagementManager(tmp_storage, default_config)
        mgr.create({"cargo_type": "v", "load_number": "v", "vehicle_id": "v", "weight_kg": "v"})
        result = export_loads_report(mgr, "summary")
        assert "Total" in result

    def test_invalid_format(self, tmp_storage, default_config):
        mgr = LoadManagementManager(tmp_storage, default_config)
        with pytest.raises(ValidationError):
            export_loads_report(mgr, "xml")


class TestCleanup:
    def test_cleanup(self, tmp_storage, default_config):
        mgr = LoadManagementManager(tmp_storage, default_config)
        mgr.create(
            {"cargo_type": "v", "load_number": "v", "vehicle_id": "v", "weight_kg": "v", "pickup_date": "2020-01-01"}
        )
        result = cleanup_old_loads(mgr, "2023-01-01")
        assert result["deleted"] == 1
