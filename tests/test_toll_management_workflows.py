"""Tests for toll management workflows."""

import pytest

from fleet_ops.exceptions import NotFoundError, ValidationError
from fleet_ops.toll_management import TollManagementManager
from fleet_ops.toll_management_workflows import (
    archive_toll_record,
    batch_create_toll_records,
    bulk_update_toll_records,
    cleanup_old_toll_records,
    export_toll_records_report,
    find_duplicate_toll_records,
    restore_toll_record,
    search_toll_records,
)


class TestBatchCreate:
    def test_success(self, tmp_storage, default_config):
        mgr = TollManagementManager(tmp_storage, default_config)
        items = [
            {"amount": "val0", "date": "val1", "toll_plaza": "val2", "vehicle_id": "val3"},
            {"amount": "val0b", "date": "val1b", "toll_plaza": "val2b", "vehicle_id": "val3b"},
        ]
        result = batch_create_toll_records(mgr, items)
        assert len(result["created"]) == 2
        assert result["errors"] == []

    def test_partial_failure(self, tmp_storage, default_config):
        mgr = TollManagementManager(tmp_storage, default_config)
        items = [{"amount": "val", "date": "val", "toll_plaza": "val", "vehicle_id": "val"}, {}]
        result = batch_create_toll_records(mgr, items)
        assert len(result["created"]) == 1
        assert len(result["errors"]) == 1


class TestArchiveRestore:
    def test_archive(self, tmp_storage, default_config):
        mgr = TollManagementManager(tmp_storage, default_config)
        item = mgr.create({"amount": "v", "date": "v", "toll_plaza": "v", "vehicle_id": "v"})
        result = archive_toll_record(mgr, item["id"], reason="test")
        assert result["archived"] is True

    def test_archive_not_found(self, tmp_storage, default_config):
        mgr = TollManagementManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            archive_toll_record(mgr, "nonexistent")

    def test_restore(self, tmp_storage, default_config):
        mgr = TollManagementManager(tmp_storage, default_config)
        item = mgr.create({"amount": "v", "date": "v", "toll_plaza": "v", "vehicle_id": "v"})
        archive_toll_record(mgr, item["id"])
        result = restore_toll_record(mgr, item["id"])
        assert result["archived"] is False

    def test_restore_not_archived(self, tmp_storage, default_config):
        mgr = TollManagementManager(tmp_storage, default_config)
        item = mgr.create({"amount": "v", "date": "v", "toll_plaza": "v", "vehicle_id": "v"})
        with pytest.raises(ValidationError):
            restore_toll_record(mgr, item["id"])


class TestBulkUpdate:
    def test_bulk(self, tmp_storage, default_config):
        mgr = TollManagementManager(tmp_storage, default_config)
        item = mgr.create({"amount": "v", "date": "v", "toll_plaza": "v", "vehicle_id": "v"})
        result = bulk_update_toll_records(mgr, [{"id": item["id"], "data": {}}])
        assert len(result["updated"]) == 1


class TestSearch:
    def test_search(self, tmp_storage, default_config):
        mgr = TollManagementManager(tmp_storage, default_config)
        mgr.create({"amount": "v", "date": "v", "toll_plaza": "v", "vehicle_id": "v"})
        result = search_toll_records(mgr, {"amount": "v"})
        assert len(result) == 1


class TestDuplicates:
    def test_find(self, tmp_storage, default_config):
        mgr = TollManagementManager(tmp_storage, default_config)
        mgr.create({"amount": "same", "date": "same", "toll_plaza": "same", "vehicle_id": "same"})
        mgr.create({"amount": "same", "date": "same", "toll_plaza": "same", "vehicle_id": "same"})
        result = find_duplicate_toll_records(mgr, "amount")
        assert len(result) >= 1


class TestExport:
    def test_json_export(self, tmp_storage, default_config):
        mgr = TollManagementManager(tmp_storage, default_config)
        mgr.create({"amount": "v", "date": "v", "toll_plaza": "v", "vehicle_id": "v"})
        result = export_toll_records_report(mgr, "json")
        assert "v" in result

    def test_summary_export(self, tmp_storage, default_config):
        mgr = TollManagementManager(tmp_storage, default_config)
        mgr.create({"amount": "v", "date": "v", "toll_plaza": "v", "vehicle_id": "v"})
        result = export_toll_records_report(mgr, "summary")
        assert "Total" in result

    def test_invalid_format(self, tmp_storage, default_config):
        mgr = TollManagementManager(tmp_storage, default_config)
        with pytest.raises(ValidationError):
            export_toll_records_report(mgr, "xml")


class TestCleanup:
    def test_cleanup(self, tmp_storage, default_config):
        mgr = TollManagementManager(tmp_storage, default_config)
        mgr.create({"amount": "v", "date": "v", "toll_plaza": "v", "vehicle_id": "v", "transaction_date": "2020-01-01"})
        result = cleanup_old_toll_records(mgr, "2023-01-01")
        assert result["deleted"] == 1
