"""Tests for training records workflows."""

import pytest

from fleet_ops.exceptions import NotFoundError, ValidationError
from fleet_ops.training_records import TrainingRecordsManager
from fleet_ops.training_records_workflows import (
    archive_training,
    batch_create_training_records,
    bulk_update_training_records,
    cleanup_old_training_records,
    export_training_records_report,
    find_duplicate_training_records,
    restore_training,
    search_training_records,
)


class TestBatchCreate:
    def test_success(self, tmp_storage, default_config):
        mgr = TrainingRecordsManager(tmp_storage, default_config)
        items = [
            {"driver_id": "val0", "trainer": "val1", "training_date": "val2", "training_type": "val3"},
            {"driver_id": "val0b", "trainer": "val1b", "training_date": "val2b", "training_type": "val3b"},
        ]
        result = batch_create_training_records(mgr, items)
        assert len(result["created"]) == 2
        assert result["errors"] == []

    def test_partial_failure(self, tmp_storage, default_config):
        mgr = TrainingRecordsManager(tmp_storage, default_config)
        items = [{"driver_id": "val", "trainer": "val", "training_date": "val", "training_type": "val"}, {}]
        result = batch_create_training_records(mgr, items)
        assert len(result["created"]) == 1
        assert len(result["errors"]) == 1


class TestArchiveRestore:
    def test_archive(self, tmp_storage, default_config):
        mgr = TrainingRecordsManager(tmp_storage, default_config)
        item = mgr.create({"driver_id": "v", "trainer": "v", "training_date": "v", "training_type": "v"})
        result = archive_training(mgr, item["id"], reason="test")
        assert result["archived"] is True

    def test_archive_not_found(self, tmp_storage, default_config):
        mgr = TrainingRecordsManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            archive_training(mgr, "nonexistent")

    def test_restore(self, tmp_storage, default_config):
        mgr = TrainingRecordsManager(tmp_storage, default_config)
        item = mgr.create({"driver_id": "v", "trainer": "v", "training_date": "v", "training_type": "v"})
        archive_training(mgr, item["id"])
        result = restore_training(mgr, item["id"])
        assert result["archived"] is False

    def test_restore_not_archived(self, tmp_storage, default_config):
        mgr = TrainingRecordsManager(tmp_storage, default_config)
        item = mgr.create({"driver_id": "v", "trainer": "v", "training_date": "v", "training_type": "v"})
        with pytest.raises(ValidationError):
            restore_training(mgr, item["id"])


class TestBulkUpdate:
    def test_bulk(self, tmp_storage, default_config):
        mgr = TrainingRecordsManager(tmp_storage, default_config)
        item = mgr.create({"driver_id": "v", "trainer": "v", "training_date": "v", "training_type": "v"})
        result = bulk_update_training_records(mgr, [{"id": item["id"], "data": {}}])
        assert len(result["updated"]) == 1


class TestSearch:
    def test_search(self, tmp_storage, default_config):
        mgr = TrainingRecordsManager(tmp_storage, default_config)
        mgr.create({"driver_id": "v", "trainer": "v", "training_date": "v", "training_type": "v"})
        result = search_training_records(mgr, {"driver_id": "v"})
        assert len(result) == 1


class TestDuplicates:
    def test_find(self, tmp_storage, default_config):
        mgr = TrainingRecordsManager(tmp_storage, default_config)
        mgr.create({"driver_id": "same", "trainer": "same", "training_date": "same", "training_type": "same"})
        mgr.create({"driver_id": "same", "trainer": "same", "training_date": "same", "training_type": "same"})
        result = find_duplicate_training_records(mgr, "driver_id")
        assert len(result) >= 1


class TestExport:
    def test_json_export(self, tmp_storage, default_config):
        mgr = TrainingRecordsManager(tmp_storage, default_config)
        mgr.create({"driver_id": "v", "trainer": "v", "training_date": "v", "training_type": "v"})
        result = export_training_records_report(mgr, "json")
        assert "v" in result

    def test_summary_export(self, tmp_storage, default_config):
        mgr = TrainingRecordsManager(tmp_storage, default_config)
        mgr.create({"driver_id": "v", "trainer": "v", "training_date": "v", "training_type": "v"})
        result = export_training_records_report(mgr, "summary")
        assert "Total" in result

    def test_invalid_format(self, tmp_storage, default_config):
        mgr = TrainingRecordsManager(tmp_storage, default_config)
        with pytest.raises(ValidationError):
            export_training_records_report(mgr, "xml")


class TestCleanup:
    def test_cleanup(self, tmp_storage, default_config):
        mgr = TrainingRecordsManager(tmp_storage, default_config)
        mgr.create(
            {
                "driver_id": "v",
                "trainer": "v",
                "training_date": "v",
                "training_type": "v",
                "completion_date": "2020-01-01",
            }
        )
        result = cleanup_old_training_records(mgr, "2023-01-01")
        assert result["deleted"] == 1
