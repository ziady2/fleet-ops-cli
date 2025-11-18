"""Tests for telematics workflows."""

import pytest

from fleet_ops.exceptions import NotFoundError, ValidationError
from fleet_ops.telematics import TelematicsManager
from fleet_ops.telematics_workflows import (
    archive_telematics_record,
    batch_create_telematics_records,
    bulk_update_telematics_records,
    cleanup_old_telematics_records,
    export_telematics_records_report,
    find_duplicate_telematics_records,
    restore_telematics_record,
    search_telematics_records,
)


class TestBatchCreate:
    def test_success(self, tmp_storage, default_config):
        mgr = TelematicsManager(tmp_storage, default_config)
        items = [
            {"data_type": "val0", "device_id": "val1", "timestamp": "val2", "vehicle_id": "val3"},
            {"data_type": "val0b", "device_id": "val1b", "timestamp": "val2b", "vehicle_id": "val3b"},
        ]
        result = batch_create_telematics_records(mgr, items)
        assert len(result["created"]) == 2
        assert result["errors"] == []

    def test_partial_failure(self, tmp_storage, default_config):
        mgr = TelematicsManager(tmp_storage, default_config)
        items = [{"data_type": "val", "device_id": "val", "timestamp": "val", "vehicle_id": "val"}, {}]
        result = batch_create_telematics_records(mgr, items)
        assert len(result["created"]) == 1
        assert len(result["errors"]) == 1


class TestArchiveRestore:
    def test_archive(self, tmp_storage, default_config):
        mgr = TelematicsManager(tmp_storage, default_config)
        item = mgr.create({"data_type": "v", "device_id": "v", "timestamp": "v", "vehicle_id": "v"})
        result = archive_telematics_record(mgr, item["id"], reason="test")
        assert result["archived"] is True

    def test_archive_not_found(self, tmp_storage, default_config):
        mgr = TelematicsManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            archive_telematics_record(mgr, "nonexistent")

    def test_restore(self, tmp_storage, default_config):
        mgr = TelematicsManager(tmp_storage, default_config)
        item = mgr.create({"data_type": "v", "device_id": "v", "timestamp": "v", "vehicle_id": "v"})
        archive_telematics_record(mgr, item["id"])
        result = restore_telematics_record(mgr, item["id"])
        assert result["archived"] is False

    def test_restore_not_archived(self, tmp_storage, default_config):
        mgr = TelematicsManager(tmp_storage, default_config)
        item = mgr.create({"data_type": "v", "device_id": "v", "timestamp": "v", "vehicle_id": "v"})
        with pytest.raises(ValidationError):
            restore_telematics_record(mgr, item["id"])


class TestBulkUpdate:
    def test_bulk(self, tmp_storage, default_config):
        mgr = TelematicsManager(tmp_storage, default_config)
        item = mgr.create({"data_type": "v", "device_id": "v", "timestamp": "v", "vehicle_id": "v"})
        result = bulk_update_telematics_records(mgr, [{"id": item["id"], "data": {}}])
        assert len(result["updated"]) == 1


class TestSearch:
    def test_search(self, tmp_storage, default_config):
        mgr = TelematicsManager(tmp_storage, default_config)
        mgr.create({"data_type": "v", "device_id": "v", "timestamp": "v", "vehicle_id": "v"})
        result = search_telematics_records(mgr, {"data_type": "v"})
        assert len(result) == 1


class TestDuplicates:
    def test_find(self, tmp_storage, default_config):
        mgr = TelematicsManager(tmp_storage, default_config)
        mgr.create({"data_type": "same", "device_id": "same", "timestamp": "same", "vehicle_id": "same"})
        mgr.create({"data_type": "same", "device_id": "same", "timestamp": "same", "vehicle_id": "same"})
        result = find_duplicate_telematics_records(mgr, "data_type")
        assert len(result) >= 1


class TestExport:
    def test_json_export(self, tmp_storage, default_config):
        mgr = TelematicsManager(tmp_storage, default_config)
        mgr.create({"data_type": "v", "device_id": "v", "timestamp": "v", "vehicle_id": "v"})
        result = export_telematics_records_report(mgr, "json")
        assert "v" in result

    def test_summary_export(self, tmp_storage, default_config):
        mgr = TelematicsManager(tmp_storage, default_config)
        mgr.create({"data_type": "v", "device_id": "v", "timestamp": "v", "vehicle_id": "v"})
        result = export_telematics_records_report(mgr, "summary")
        assert "Total" in result

    def test_invalid_format(self, tmp_storage, default_config):
        mgr = TelematicsManager(tmp_storage, default_config)
        with pytest.raises(ValidationError):
            export_telematics_records_report(mgr, "xml")


class TestCleanup:
    def test_cleanup(self, tmp_storage, default_config):
        mgr = TelematicsManager(tmp_storage, default_config)
        mgr.create(
            {"data_type": "v", "device_id": "v", "timestamp": "v", "vehicle_id": "v", "recorded_at": "2020-01-01"}
        )
        result = cleanup_old_telematics_records(mgr, "2023-01-01")
        assert result["deleted"] == 1
