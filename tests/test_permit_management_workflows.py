"""Tests for permit management workflows."""

import pytest

from fleet_ops.exceptions import NotFoundError, ValidationError
from fleet_ops.permit_management import PermitManagementManager
from fleet_ops.permit_management_workflows import (
    archive_permit,
    batch_create_permits,
    bulk_update_permits,
    cleanup_old_permits,
    export_permits_report,
    find_duplicate_permits,
    restore_permit,
    search_permits,
)


class TestBatchCreate:
    def test_success(self, tmp_storage, default_config):
        mgr = PermitManagementManager(tmp_storage, default_config)
        items = [
            {"issue_date": "val0", "permit_number": "val1", "permit_type": "val2", "vehicle_id": "val3"},
            {"issue_date": "val0b", "permit_number": "val1b", "permit_type": "val2b", "vehicle_id": "val3b"},
        ]
        result = batch_create_permits(mgr, items)
        assert len(result["created"]) == 2
        assert result["errors"] == []

    def test_partial_failure(self, tmp_storage, default_config):
        mgr = PermitManagementManager(tmp_storage, default_config)
        items = [{"issue_date": "val", "permit_number": "val", "permit_type": "val", "vehicle_id": "val"}, {}]
        result = batch_create_permits(mgr, items)
        assert len(result["created"]) == 1
        assert len(result["errors"]) == 1


class TestArchiveRestore:
    def test_archive(self, tmp_storage, default_config):
        mgr = PermitManagementManager(tmp_storage, default_config)
        item = mgr.create({"issue_date": "v", "permit_number": "v", "permit_type": "v", "vehicle_id": "v"})
        result = archive_permit(mgr, item["id"], reason="test")
        assert result["archived"] is True

    def test_archive_not_found(self, tmp_storage, default_config):
        mgr = PermitManagementManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            archive_permit(mgr, "nonexistent")

    def test_restore(self, tmp_storage, default_config):
        mgr = PermitManagementManager(tmp_storage, default_config)
        item = mgr.create({"issue_date": "v", "permit_number": "v", "permit_type": "v", "vehicle_id": "v"})
        archive_permit(mgr, item["id"])
        result = restore_permit(mgr, item["id"])
        assert result["archived"] is False

    def test_restore_not_archived(self, tmp_storage, default_config):
        mgr = PermitManagementManager(tmp_storage, default_config)
        item = mgr.create({"issue_date": "v", "permit_number": "v", "permit_type": "v", "vehicle_id": "v"})
        with pytest.raises(ValidationError):
            restore_permit(mgr, item["id"])


class TestBulkUpdate:
    def test_bulk(self, tmp_storage, default_config):
        mgr = PermitManagementManager(tmp_storage, default_config)
        item = mgr.create({"issue_date": "v", "permit_number": "v", "permit_type": "v", "vehicle_id": "v"})
        result = bulk_update_permits(mgr, [{"id": item["id"], "data": {}}])
        assert len(result["updated"]) == 1


class TestSearch:
    def test_search(self, tmp_storage, default_config):
        mgr = PermitManagementManager(tmp_storage, default_config)
        mgr.create({"issue_date": "v", "permit_number": "v", "permit_type": "v", "vehicle_id": "v"})
        result = search_permits(mgr, {"issue_date": "v"})
        assert len(result) == 1


class TestDuplicates:
    def test_find(self, tmp_storage, default_config):
        mgr = PermitManagementManager(tmp_storage, default_config)
        mgr.create({"issue_date": "same", "permit_number": "same", "permit_type": "same", "vehicle_id": "same"})
        mgr.create({"issue_date": "same", "permit_number": "same", "permit_type": "same", "vehicle_id": "same"})
        result = find_duplicate_permits(mgr, "issue_date")
        assert len(result) >= 1


class TestExport:
    def test_json_export(self, tmp_storage, default_config):
        mgr = PermitManagementManager(tmp_storage, default_config)
        mgr.create({"issue_date": "v", "permit_number": "v", "permit_type": "v", "vehicle_id": "v"})
        result = export_permits_report(mgr, "json")
        assert "v" in result

    def test_summary_export(self, tmp_storage, default_config):
        mgr = PermitManagementManager(tmp_storage, default_config)
        mgr.create({"issue_date": "v", "permit_number": "v", "permit_type": "v", "vehicle_id": "v"})
        result = export_permits_report(mgr, "summary")
        assert "Total" in result

    def test_invalid_format(self, tmp_storage, default_config):
        mgr = PermitManagementManager(tmp_storage, default_config)
        with pytest.raises(ValidationError):
            export_permits_report(mgr, "xml")


class TestCleanup:
    def test_cleanup(self, tmp_storage, default_config):
        mgr = PermitManagementManager(tmp_storage, default_config)
        mgr.create(
            {
                "issue_date": "v",
                "permit_number": "v",
                "permit_type": "v",
                "vehicle_id": "v",
                "expiry_date": "2020-01-01",
            }
        )
        result = cleanup_old_permits(mgr, "2023-01-01")
        assert result["deleted"] == 1
