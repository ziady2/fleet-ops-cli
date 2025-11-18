"""Tests for insurance management workflows."""

import pytest

from fleet_ops.exceptions import NotFoundError, ValidationError
from fleet_ops.insurance_management import InsuranceManagementManager
from fleet_ops.insurance_management_workflows import (
    archive_policy,
    batch_create_policies,
    bulk_update_policies,
    cleanup_old_policies,
    export_policies_report,
    find_duplicate_policies,
    restore_policy,
    search_policies,
)


class TestBatchCreate:
    def test_success(self, tmp_storage, default_config):
        mgr = InsuranceManagementManager(tmp_storage, default_config)
        items = [
            {"coverage_type": "val0", "policy_number": "val1", "provider": "val2", "vehicle_id": "val3"},
            {"coverage_type": "val0b", "policy_number": "val1b", "provider": "val2b", "vehicle_id": "val3b"},
        ]
        result = batch_create_policies(mgr, items)
        assert len(result["created"]) == 2
        assert result["errors"] == []

    def test_partial_failure(self, tmp_storage, default_config):
        mgr = InsuranceManagementManager(tmp_storage, default_config)
        items = [{"coverage_type": "val", "policy_number": "val", "provider": "val", "vehicle_id": "val"}, {}]
        result = batch_create_policies(mgr, items)
        assert len(result["created"]) == 1
        assert len(result["errors"]) == 1


class TestArchiveRestore:
    def test_archive(self, tmp_storage, default_config):
        mgr = InsuranceManagementManager(tmp_storage, default_config)
        item = mgr.create({"coverage_type": "v", "policy_number": "v", "provider": "v", "vehicle_id": "v"})
        result = archive_policy(mgr, item["id"], reason="test")
        assert result["archived"] is True

    def test_archive_not_found(self, tmp_storage, default_config):
        mgr = InsuranceManagementManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            archive_policy(mgr, "nonexistent")

    def test_restore(self, tmp_storage, default_config):
        mgr = InsuranceManagementManager(tmp_storage, default_config)
        item = mgr.create({"coverage_type": "v", "policy_number": "v", "provider": "v", "vehicle_id": "v"})
        archive_policy(mgr, item["id"])
        result = restore_policy(mgr, item["id"])
        assert result["archived"] is False

    def test_restore_not_archived(self, tmp_storage, default_config):
        mgr = InsuranceManagementManager(tmp_storage, default_config)
        item = mgr.create({"coverage_type": "v", "policy_number": "v", "provider": "v", "vehicle_id": "v"})
        with pytest.raises(ValidationError):
            restore_policy(mgr, item["id"])


class TestBulkUpdate:
    def test_bulk(self, tmp_storage, default_config):
        mgr = InsuranceManagementManager(tmp_storage, default_config)
        item = mgr.create({"coverage_type": "v", "policy_number": "v", "provider": "v", "vehicle_id": "v"})
        result = bulk_update_policies(mgr, [{"id": item["id"], "data": {}}])
        assert len(result["updated"]) == 1


class TestSearch:
    def test_search(self, tmp_storage, default_config):
        mgr = InsuranceManagementManager(tmp_storage, default_config)
        mgr.create({"coverage_type": "v", "policy_number": "v", "provider": "v", "vehicle_id": "v"})
        result = search_policies(mgr, {"coverage_type": "v"})
        assert len(result) == 1


class TestDuplicates:
    def test_find(self, tmp_storage, default_config):
        mgr = InsuranceManagementManager(tmp_storage, default_config)
        mgr.create({"coverage_type": "same", "policy_number": "same", "provider": "same", "vehicle_id": "same"})
        mgr.create({"coverage_type": "same", "policy_number": "same", "provider": "same", "vehicle_id": "same"})
        result = find_duplicate_policies(mgr, "coverage_type")
        assert len(result) >= 1


class TestExport:
    def test_json_export(self, tmp_storage, default_config):
        mgr = InsuranceManagementManager(tmp_storage, default_config)
        mgr.create({"coverage_type": "v", "policy_number": "v", "provider": "v", "vehicle_id": "v"})
        result = export_policies_report(mgr, "json")
        assert "v" in result

    def test_summary_export(self, tmp_storage, default_config):
        mgr = InsuranceManagementManager(tmp_storage, default_config)
        mgr.create({"coverage_type": "v", "policy_number": "v", "provider": "v", "vehicle_id": "v"})
        result = export_policies_report(mgr, "summary")
        assert "Total" in result

    def test_invalid_format(self, tmp_storage, default_config):
        mgr = InsuranceManagementManager(tmp_storage, default_config)
        with pytest.raises(ValidationError):
            export_policies_report(mgr, "xml")


class TestCleanup:
    def test_cleanup(self, tmp_storage, default_config):
        mgr = InsuranceManagementManager(tmp_storage, default_config)
        mgr.create(
            {
                "coverage_type": "v",
                "policy_number": "v",
                "provider": "v",
                "vehicle_id": "v",
                "expiry_date": "2020-01-01",
            }
        )
        result = cleanup_old_policies(mgr, "2023-01-01")
        assert result["deleted"] == 1
