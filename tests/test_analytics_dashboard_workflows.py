"""Tests for analytics dashboard workflows."""

import pytest

from fleet_ops.analytics_dashboard import AnalyticsDashboardManager
from fleet_ops.analytics_dashboard_workflows import (
    archive_report,
    batch_create_reports,
    bulk_update_reports,
    cleanup_old_reports,
    export_reports_report,
    find_duplicate_reports,
    restore_report,
    search_reports,
)
from fleet_ops.exceptions import NotFoundError, ValidationError


class TestBatchCreate:
    def test_success(self, tmp_storage, default_config):
        mgr = AnalyticsDashboardManager(tmp_storage, default_config)
        items = [
            {"period_end": "val0", "period_start": "val1", "report_name": "val2", "report_type": "val3"},
            {"period_end": "val0b", "period_start": "val1b", "report_name": "val2b", "report_type": "val3b"},
        ]
        result = batch_create_reports(mgr, items)
        assert len(result["created"]) == 2
        assert result["errors"] == []

    def test_partial_failure(self, tmp_storage, default_config):
        mgr = AnalyticsDashboardManager(tmp_storage, default_config)
        items = [{"period_end": "val", "period_start": "val", "report_name": "val", "report_type": "val"}, {}]
        result = batch_create_reports(mgr, items)
        assert len(result["created"]) == 1
        assert len(result["errors"]) == 1


class TestArchiveRestore:
    def test_archive(self, tmp_storage, default_config):
        mgr = AnalyticsDashboardManager(tmp_storage, default_config)
        item = mgr.create({"period_end": "v", "period_start": "v", "report_name": "v", "report_type": "v"})
        result = archive_report(mgr, item["id"], reason="test")
        assert result["archived"] is True

    def test_archive_not_found(self, tmp_storage, default_config):
        mgr = AnalyticsDashboardManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            archive_report(mgr, "nonexistent")

    def test_restore(self, tmp_storage, default_config):
        mgr = AnalyticsDashboardManager(tmp_storage, default_config)
        item = mgr.create({"period_end": "v", "period_start": "v", "report_name": "v", "report_type": "v"})
        archive_report(mgr, item["id"])
        result = restore_report(mgr, item["id"])
        assert result["archived"] is False

    def test_restore_not_archived(self, tmp_storage, default_config):
        mgr = AnalyticsDashboardManager(tmp_storage, default_config)
        item = mgr.create({"period_end": "v", "period_start": "v", "report_name": "v", "report_type": "v"})
        with pytest.raises(ValidationError):
            restore_report(mgr, item["id"])


class TestBulkUpdate:
    def test_bulk(self, tmp_storage, default_config):
        mgr = AnalyticsDashboardManager(tmp_storage, default_config)
        item = mgr.create({"period_end": "v", "period_start": "v", "report_name": "v", "report_type": "v"})
        result = bulk_update_reports(mgr, [{"id": item["id"], "data": {}}])
        assert len(result["updated"]) == 1


class TestSearch:
    def test_search(self, tmp_storage, default_config):
        mgr = AnalyticsDashboardManager(tmp_storage, default_config)
        mgr.create({"period_end": "v", "period_start": "v", "report_name": "v", "report_type": "v"})
        result = search_reports(mgr, {"period_end": "v"})
        assert len(result) == 1


class TestDuplicates:
    def test_find(self, tmp_storage, default_config):
        mgr = AnalyticsDashboardManager(tmp_storage, default_config)
        mgr.create({"period_end": "same", "period_start": "same", "report_name": "same", "report_type": "same"})
        mgr.create({"period_end": "same", "period_start": "same", "report_name": "same", "report_type": "same"})
        result = find_duplicate_reports(mgr, "period_end")
        assert len(result) >= 1


class TestExport:
    def test_json_export(self, tmp_storage, default_config):
        mgr = AnalyticsDashboardManager(tmp_storage, default_config)
        mgr.create({"period_end": "v", "period_start": "v", "report_name": "v", "report_type": "v"})
        result = export_reports_report(mgr, "json")
        assert "v" in result

    def test_summary_export(self, tmp_storage, default_config):
        mgr = AnalyticsDashboardManager(tmp_storage, default_config)
        mgr.create({"period_end": "v", "period_start": "v", "report_name": "v", "report_type": "v"})
        result = export_reports_report(mgr, "summary")
        assert "Total" in result

    def test_invalid_format(self, tmp_storage, default_config):
        mgr = AnalyticsDashboardManager(tmp_storage, default_config)
        with pytest.raises(ValidationError):
            export_reports_report(mgr, "xml")


class TestCleanup:
    def test_cleanup(self, tmp_storage, default_config):
        mgr = AnalyticsDashboardManager(tmp_storage, default_config)
        mgr.create(
            {
                "period_end": "v",
                "period_start": "v",
                "report_name": "v",
                "report_type": "v",
                "generated_at": "2020-01-01",
            }
        )
        result = cleanup_old_reports(mgr, "2023-01-01")
        assert result["deleted"] == 1
