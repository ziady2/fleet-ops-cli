"""Tests for compliance monitoring workflows."""

import pytest

from fleet_ops.compliance_monitoring import ComplianceMonitoringManager
from fleet_ops.compliance_monitoring_workflows import (
    archive_compliance_record,
    batch_create_compliance_records,
    bulk_update_compliance_records,
    cleanup_old_compliance_records,
    export_compliance_records_report,
    find_duplicate_compliance_records,
    restore_compliance_record,
    search_compliance_records,
)
from fleet_ops.exceptions import NotFoundError, ValidationError


class TestBatchCreate:
    def test_success(self, tmp_storage, default_config):
        mgr = ComplianceMonitoringManager(tmp_storage, default_config)
        items = [
            {"compliance_status": "val0", "entity_id": "val1", "entity_type": "val2", "regulation": "val3"},
            {"compliance_status": "val0b", "entity_id": "val1b", "entity_type": "val2b", "regulation": "val3b"},
        ]
        result = batch_create_compliance_records(mgr, items)
        assert len(result["created"]) == 2
        assert result["errors"] == []

    def test_partial_failure(self, tmp_storage, default_config):
        mgr = ComplianceMonitoringManager(tmp_storage, default_config)
        items = [{"compliance_status": "val", "entity_id": "val", "entity_type": "val", "regulation": "val"}, {}]
        result = batch_create_compliance_records(mgr, items)
        assert len(result["created"]) == 1
        assert len(result["errors"]) == 1


class TestArchiveRestore:
    def test_archive(self, tmp_storage, default_config):
        mgr = ComplianceMonitoringManager(tmp_storage, default_config)
        item = mgr.create({"compliance_status": "v", "entity_id": "v", "entity_type": "v", "regulation": "v"})
        result = archive_compliance_record(mgr, item["id"], reason="test")
        assert result["archived"] is True

    def test_archive_not_found(self, tmp_storage, default_config):
        mgr = ComplianceMonitoringManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            archive_compliance_record(mgr, "nonexistent")

    def test_restore(self, tmp_storage, default_config):
        mgr = ComplianceMonitoringManager(tmp_storage, default_config)
        item = mgr.create({"compliance_status": "v", "entity_id": "v", "entity_type": "v", "regulation": "v"})
        archive_compliance_record(mgr, item["id"])
        result = restore_compliance_record(mgr, item["id"])
        assert result["archived"] is False

    def test_restore_not_archived(self, tmp_storage, default_config):
        mgr = ComplianceMonitoringManager(tmp_storage, default_config)
        item = mgr.create({"compliance_status": "v", "entity_id": "v", "entity_type": "v", "regulation": "v"})
        with pytest.raises(ValidationError):
            restore_compliance_record(mgr, item["id"])


class TestBulkUpdate:
    def test_bulk(self, tmp_storage, default_config):
        mgr = ComplianceMonitoringManager(tmp_storage, default_config)
        item = mgr.create({"compliance_status": "v", "entity_id": "v", "entity_type": "v", "regulation": "v"})
        result = bulk_update_compliance_records(mgr, [{"id": item["id"], "data": {}}])
        assert len(result["updated"]) == 1


class TestSearch:
    def test_search(self, tmp_storage, default_config):
        mgr = ComplianceMonitoringManager(tmp_storage, default_config)
        mgr.create({"compliance_status": "v", "entity_id": "v", "entity_type": "v", "regulation": "v"})
        result = search_compliance_records(mgr, {"compliance_status": "v"})
        assert len(result) == 1


class TestDuplicates:
    def test_find(self, tmp_storage, default_config):
        mgr = ComplianceMonitoringManager(tmp_storage, default_config)
        mgr.create({"compliance_status": "same", "entity_id": "same", "entity_type": "same", "regulation": "same"})
        mgr.create({"compliance_status": "same", "entity_id": "same", "entity_type": "same", "regulation": "same"})
        result = find_duplicate_compliance_records(mgr, "compliance_status")
        assert len(result) >= 1


class TestExport:
    def test_json_export(self, tmp_storage, default_config):
        mgr = ComplianceMonitoringManager(tmp_storage, default_config)
        mgr.create({"compliance_status": "v", "entity_id": "v", "entity_type": "v", "regulation": "v"})
        result = export_compliance_records_report(mgr, "json")
        assert "v" in result

    def test_summary_export(self, tmp_storage, default_config):
        mgr = ComplianceMonitoringManager(tmp_storage, default_config)
        mgr.create({"compliance_status": "v", "entity_id": "v", "entity_type": "v", "regulation": "v"})
        result = export_compliance_records_report(mgr, "summary")
        assert "Total" in result

    def test_invalid_format(self, tmp_storage, default_config):
        mgr = ComplianceMonitoringManager(tmp_storage, default_config)
        with pytest.raises(ValidationError):
            export_compliance_records_report(mgr, "xml")


class TestCleanup:
    def test_cleanup(self, tmp_storage, default_config):
        mgr = ComplianceMonitoringManager(tmp_storage, default_config)
        mgr.create(
            {
                "compliance_status": "v",
                "entity_id": "v",
                "entity_type": "v",
                "regulation": "v",
                "expiry_date": "2020-01-01",
            }
        )
        result = cleanup_old_compliance_records(mgr, "2023-01-01")
        assert result["deleted"] == 1
