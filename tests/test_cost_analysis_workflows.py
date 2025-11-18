"""Tests for cost analysis workflows."""

import pytest

from fleet_ops.cost_analysis import CostAnalysisManager
from fleet_ops.cost_analysis_workflows import (
    archive_cost_entry,
    batch_create_cost_entries,
    bulk_update_cost_entries,
    cleanup_old_cost_entries,
    export_cost_entries_report,
    find_duplicate_cost_entries,
    restore_cost_entry,
    search_cost_entries,
)
from fleet_ops.exceptions import NotFoundError, ValidationError


class TestBatchCreate:
    def test_success(self, tmp_storage, default_config):
        mgr = CostAnalysisManager(tmp_storage, default_config)
        items = [
            {"amount": "val0", "category": "val1", "date": "val2", "description": "val3"},
            {"amount": "val0b", "category": "val1b", "date": "val2b", "description": "val3b"},
        ]
        result = batch_create_cost_entries(mgr, items)
        assert len(result["created"]) == 2
        assert result["errors"] == []

    def test_partial_failure(self, tmp_storage, default_config):
        mgr = CostAnalysisManager(tmp_storage, default_config)
        items = [{"amount": "val", "category": "val", "date": "val", "description": "val"}, {}]
        result = batch_create_cost_entries(mgr, items)
        assert len(result["created"]) == 1
        assert len(result["errors"]) == 1


class TestArchiveRestore:
    def test_archive(self, tmp_storage, default_config):
        mgr = CostAnalysisManager(tmp_storage, default_config)
        item = mgr.create({"amount": "v", "category": "v", "date": "v", "description": "v"})
        result = archive_cost_entry(mgr, item["id"], reason="test")
        assert result["archived"] is True

    def test_archive_not_found(self, tmp_storage, default_config):
        mgr = CostAnalysisManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            archive_cost_entry(mgr, "nonexistent")

    def test_restore(self, tmp_storage, default_config):
        mgr = CostAnalysisManager(tmp_storage, default_config)
        item = mgr.create({"amount": "v", "category": "v", "date": "v", "description": "v"})
        archive_cost_entry(mgr, item["id"])
        result = restore_cost_entry(mgr, item["id"])
        assert result["archived"] is False

    def test_restore_not_archived(self, tmp_storage, default_config):
        mgr = CostAnalysisManager(tmp_storage, default_config)
        item = mgr.create({"amount": "v", "category": "v", "date": "v", "description": "v"})
        with pytest.raises(ValidationError):
            restore_cost_entry(mgr, item["id"])


class TestBulkUpdate:
    def test_bulk(self, tmp_storage, default_config):
        mgr = CostAnalysisManager(tmp_storage, default_config)
        item = mgr.create({"amount": "v", "category": "v", "date": "v", "description": "v"})
        result = bulk_update_cost_entries(mgr, [{"id": item["id"], "data": {}}])
        assert len(result["updated"]) == 1


class TestSearch:
    def test_search(self, tmp_storage, default_config):
        mgr = CostAnalysisManager(tmp_storage, default_config)
        mgr.create({"amount": "v", "category": "v", "date": "v", "description": "v"})
        result = search_cost_entries(mgr, {"amount": "v"})
        assert len(result) == 1


class TestDuplicates:
    def test_find(self, tmp_storage, default_config):
        mgr = CostAnalysisManager(tmp_storage, default_config)
        mgr.create({"amount": "same", "category": "same", "date": "same", "description": "same"})
        mgr.create({"amount": "same", "category": "same", "date": "same", "description": "same"})
        result = find_duplicate_cost_entries(mgr, "amount")
        assert len(result) >= 1


class TestExport:
    def test_json_export(self, tmp_storage, default_config):
        mgr = CostAnalysisManager(tmp_storage, default_config)
        mgr.create({"amount": "v", "category": "v", "date": "v", "description": "v"})
        result = export_cost_entries_report(mgr, "json")
        assert "v" in result

    def test_summary_export(self, tmp_storage, default_config):
        mgr = CostAnalysisManager(tmp_storage, default_config)
        mgr.create({"amount": "v", "category": "v", "date": "v", "description": "v"})
        result = export_cost_entries_report(mgr, "summary")
        assert "Total" in result

    def test_invalid_format(self, tmp_storage, default_config):
        mgr = CostAnalysisManager(tmp_storage, default_config)
        with pytest.raises(ValidationError):
            export_cost_entries_report(mgr, "xml")


class TestCleanup:
    def test_cleanup(self, tmp_storage, default_config):
        mgr = CostAnalysisManager(tmp_storage, default_config)
        mgr.create({"amount": "v", "category": "v", "date": "v", "description": "v", "transaction_date": "2020-01-01"})
        result = cleanup_old_cost_entries(mgr, "2023-01-01")
        assert result["deleted"] == 1
