"""Tests for accident reporting workflows."""

import pytest

from fleet_ops.accident_reporting import AccidentReportingManager
from fleet_ops.accident_reporting_workflows import (
    archive_accident,
    batch_create_accidents,
    bulk_update_accidents,
    cleanup_old_accidents,
    export_accidents_report,
    find_duplicate_accidents,
    restore_accident,
    search_accidents,
)
from fleet_ops.exceptions import NotFoundError, ValidationError


class TestBatchCreate:
    def test_success(self, tmp_storage, default_config):
        mgr = AccidentReportingManager(tmp_storage, default_config)
        items = [
            {"date": "val0", "location": "val1", "report_number": "val2", "vehicle_id": "val3"},
            {"date": "val0b", "location": "val1b", "report_number": "val2b", "vehicle_id": "val3b"},
        ]
        result = batch_create_accidents(mgr, items)
        assert len(result["created"]) == 2
        assert result["errors"] == []

    def test_partial_failure(self, tmp_storage, default_config):
        mgr = AccidentReportingManager(tmp_storage, default_config)
        items = [{"date": "val", "location": "val", "report_number": "val", "vehicle_id": "val"}, {}]
        result = batch_create_accidents(mgr, items)
        assert len(result["created"]) == 1
        assert len(result["errors"]) == 1


class TestArchiveRestore:
    def test_archive(self, tmp_storage, default_config):
        mgr = AccidentReportingManager(tmp_storage, default_config)
        item = mgr.create({"date": "v", "location": "v", "report_number": "v", "vehicle_id": "v"})
        result = archive_accident(mgr, item["id"], reason="test")
        assert result["archived"] is True

    def test_archive_not_found(self, tmp_storage, default_config):
        mgr = AccidentReportingManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            archive_accident(mgr, "nonexistent")

    def test_restore(self, tmp_storage, default_config):
        mgr = AccidentReportingManager(tmp_storage, default_config)
        item = mgr.create({"date": "v", "location": "v", "report_number": "v", "vehicle_id": "v"})
        archive_accident(mgr, item["id"])
        result = restore_accident(mgr, item["id"])
        assert result["archived"] is False

    def test_restore_not_archived(self, tmp_storage, default_config):
        mgr = AccidentReportingManager(tmp_storage, default_config)
        item = mgr.create({"date": "v", "location": "v", "report_number": "v", "vehicle_id": "v"})
        with pytest.raises(ValidationError):
            restore_accident(mgr, item["id"])


class TestBulkUpdate:
    def test_bulk(self, tmp_storage, default_config):
        mgr = AccidentReportingManager(tmp_storage, default_config)
        item = mgr.create({"date": "v", "location": "v", "report_number": "v", "vehicle_id": "v"})
        result = bulk_update_accidents(mgr, [{"id": item["id"], "data": {}}])
        assert len(result["updated"]) == 1


class TestSearch:
    def test_search(self, tmp_storage, default_config):
        mgr = AccidentReportingManager(tmp_storage, default_config)
        mgr.create({"date": "v", "location": "v", "report_number": "v", "vehicle_id": "v"})
        result = search_accidents(mgr, {"date": "v"})
        assert len(result) == 1


class TestDuplicates:
    def test_find(self, tmp_storage, default_config):
        mgr = AccidentReportingManager(tmp_storage, default_config)
        mgr.create({"date": "same", "location": "same", "report_number": "same", "vehicle_id": "same"})
        mgr.create({"date": "same", "location": "same", "report_number": "same", "vehicle_id": "same"})
        result = find_duplicate_accidents(mgr, "date")
        assert len(result) >= 1


class TestExport:
    def test_json_export(self, tmp_storage, default_config):
        mgr = AccidentReportingManager(tmp_storage, default_config)
        mgr.create({"date": "v", "location": "v", "report_number": "v", "vehicle_id": "v"})
        result = export_accidents_report(mgr, "json")
        assert "v" in result

    def test_summary_export(self, tmp_storage, default_config):
        mgr = AccidentReportingManager(tmp_storage, default_config)
        mgr.create({"date": "v", "location": "v", "report_number": "v", "vehicle_id": "v"})
        result = export_accidents_report(mgr, "summary")
        assert "Total" in result

    def test_invalid_format(self, tmp_storage, default_config):
        mgr = AccidentReportingManager(tmp_storage, default_config)
        with pytest.raises(ValidationError):
            export_accidents_report(mgr, "xml")


class TestCleanup:
    def test_cleanup(self, tmp_storage, default_config):
        mgr = AccidentReportingManager(tmp_storage, default_config)
        mgr.create(
            {"date": "v", "location": "v", "report_number": "v", "vehicle_id": "v", "incident_date": "2020-01-01"}
        )
        result = cleanup_old_accidents(mgr, "2023-01-01")
        assert result["deleted"] == 1
