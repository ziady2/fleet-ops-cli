"""Tests for customs clearance workflows."""

import pytest

from fleet_ops.customs_clearance import CustomsClearanceManager
from fleet_ops.customs_clearance_workflows import (
    archive_customs_entry,
    batch_create_customs_entries,
    bulk_update_customs_entries,
    cleanup_old_customs_entries,
    export_customs_entries_report,
    find_duplicate_customs_entries,
    restore_customs_entry,
    search_customs_entries,
)
from fleet_ops.exceptions import NotFoundError, ValidationError


class TestBatchCreate:
    def test_success(self, tmp_storage, default_config):
        mgr = CustomsClearanceManager(tmp_storage, default_config)
        items = [
            {"cargo_id": "val0", "declaration_number": "val1", "destination_country": "val2", "origin_country": "val3"},
            {
                "cargo_id": "val0b",
                "declaration_number": "val1b",
                "destination_country": "val2b",
                "origin_country": "val3b",
            },
        ]
        result = batch_create_customs_entries(mgr, items)
        assert len(result["created"]) == 2
        assert result["errors"] == []

    def test_partial_failure(self, tmp_storage, default_config):
        mgr = CustomsClearanceManager(tmp_storage, default_config)
        items = [
            {"cargo_id": "val", "declaration_number": "val", "destination_country": "val", "origin_country": "val"},
            {},
        ]
        result = batch_create_customs_entries(mgr, items)
        assert len(result["created"]) == 1
        assert len(result["errors"]) == 1


class TestArchiveRestore:
    def test_archive(self, tmp_storage, default_config):
        mgr = CustomsClearanceManager(tmp_storage, default_config)
        item = mgr.create(
            {"cargo_id": "v", "declaration_number": "v", "destination_country": "v", "origin_country": "v"}
        )
        result = archive_customs_entry(mgr, item["id"], reason="test")
        assert result["archived"] is True

    def test_archive_not_found(self, tmp_storage, default_config):
        mgr = CustomsClearanceManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            archive_customs_entry(mgr, "nonexistent")

    def test_restore(self, tmp_storage, default_config):
        mgr = CustomsClearanceManager(tmp_storage, default_config)
        item = mgr.create(
            {"cargo_id": "v", "declaration_number": "v", "destination_country": "v", "origin_country": "v"}
        )
        archive_customs_entry(mgr, item["id"])
        result = restore_customs_entry(mgr, item["id"])
        assert result["archived"] is False

    def test_restore_not_archived(self, tmp_storage, default_config):
        mgr = CustomsClearanceManager(tmp_storage, default_config)
        item = mgr.create(
            {"cargo_id": "v", "declaration_number": "v", "destination_country": "v", "origin_country": "v"}
        )
        with pytest.raises(ValidationError):
            restore_customs_entry(mgr, item["id"])


class TestBulkUpdate:
    def test_bulk(self, tmp_storage, default_config):
        mgr = CustomsClearanceManager(tmp_storage, default_config)
        item = mgr.create(
            {"cargo_id": "v", "declaration_number": "v", "destination_country": "v", "origin_country": "v"}
        )
        result = bulk_update_customs_entries(mgr, [{"id": item["id"], "data": {}}])
        assert len(result["updated"]) == 1


class TestSearch:
    def test_search(self, tmp_storage, default_config):
        mgr = CustomsClearanceManager(tmp_storage, default_config)
        mgr.create({"cargo_id": "v", "declaration_number": "v", "destination_country": "v", "origin_country": "v"})
        result = search_customs_entries(mgr, {"cargo_id": "v"})
        assert len(result) == 1


class TestDuplicates:
    def test_find(self, tmp_storage, default_config):
        mgr = CustomsClearanceManager(tmp_storage, default_config)
        mgr.create(
            {"cargo_id": "same", "declaration_number": "same", "destination_country": "same", "origin_country": "same"}
        )
        mgr.create(
            {"cargo_id": "same", "declaration_number": "same", "destination_country": "same", "origin_country": "same"}
        )
        result = find_duplicate_customs_entries(mgr, "cargo_id")
        assert len(result) >= 1


class TestExport:
    def test_json_export(self, tmp_storage, default_config):
        mgr = CustomsClearanceManager(tmp_storage, default_config)
        mgr.create({"cargo_id": "v", "declaration_number": "v", "destination_country": "v", "origin_country": "v"})
        result = export_customs_entries_report(mgr, "json")
        assert "v" in result

    def test_summary_export(self, tmp_storage, default_config):
        mgr = CustomsClearanceManager(tmp_storage, default_config)
        mgr.create({"cargo_id": "v", "declaration_number": "v", "destination_country": "v", "origin_country": "v"})
        result = export_customs_entries_report(mgr, "summary")
        assert "Total" in result

    def test_invalid_format(self, tmp_storage, default_config):
        mgr = CustomsClearanceManager(tmp_storage, default_config)
        with pytest.raises(ValidationError):
            export_customs_entries_report(mgr, "xml")


class TestCleanup:
    def test_cleanup(self, tmp_storage, default_config):
        mgr = CustomsClearanceManager(tmp_storage, default_config)
        mgr.create(
            {
                "cargo_id": "v",
                "declaration_number": "v",
                "destination_country": "v",
                "origin_country": "v",
                "submission_date": "2020-01-01",
            }
        )
        result = cleanup_old_customs_entries(mgr, "2023-01-01")
        assert result["deleted"] == 1
