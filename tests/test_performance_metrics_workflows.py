"""Tests for performance metrics workflows."""

import pytest

from fleet_ops.exceptions import NotFoundError, ValidationError
from fleet_ops.performance_metrics import PerformanceMetricsManager
from fleet_ops.performance_metrics_workflows import (
    archive_metric,
    batch_create_metrics,
    bulk_update_metrics,
    cleanup_old_metrics,
    export_metrics_report,
    find_duplicate_metrics,
    restore_metric,
    search_metrics,
)


class TestBatchCreate:
    def test_success(self, tmp_storage, default_config):
        mgr = PerformanceMetricsManager(tmp_storage, default_config)
        items = [
            {"entity_id": "val0", "entity_type": "val1", "metric_name": "val2", "metric_value": "val3"},
            {"entity_id": "val0b", "entity_type": "val1b", "metric_name": "val2b", "metric_value": "val3b"},
        ]
        result = batch_create_metrics(mgr, items)
        assert len(result["created"]) == 2
        assert result["errors"] == []

    def test_partial_failure(self, tmp_storage, default_config):
        mgr = PerformanceMetricsManager(tmp_storage, default_config)
        items = [{"entity_id": "val", "entity_type": "val", "metric_name": "val", "metric_value": "val"}, {}]
        result = batch_create_metrics(mgr, items)
        assert len(result["created"]) == 1
        assert len(result["errors"]) == 1


class TestArchiveRestore:
    def test_archive(self, tmp_storage, default_config):
        mgr = PerformanceMetricsManager(tmp_storage, default_config)
        item = mgr.create({"entity_id": "v", "entity_type": "v", "metric_name": "v", "metric_value": "v"})
        result = archive_metric(mgr, item["id"], reason="test")
        assert result["archived"] is True

    def test_archive_not_found(self, tmp_storage, default_config):
        mgr = PerformanceMetricsManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            archive_metric(mgr, "nonexistent")

    def test_restore(self, tmp_storage, default_config):
        mgr = PerformanceMetricsManager(tmp_storage, default_config)
        item = mgr.create({"entity_id": "v", "entity_type": "v", "metric_name": "v", "metric_value": "v"})
        archive_metric(mgr, item["id"])
        result = restore_metric(mgr, item["id"])
        assert result["archived"] is False

    def test_restore_not_archived(self, tmp_storage, default_config):
        mgr = PerformanceMetricsManager(tmp_storage, default_config)
        item = mgr.create({"entity_id": "v", "entity_type": "v", "metric_name": "v", "metric_value": "v"})
        with pytest.raises(ValidationError):
            restore_metric(mgr, item["id"])


class TestBulkUpdate:
    def test_bulk(self, tmp_storage, default_config):
        mgr = PerformanceMetricsManager(tmp_storage, default_config)
        item = mgr.create({"entity_id": "v", "entity_type": "v", "metric_name": "v", "metric_value": "v"})
        result = bulk_update_metrics(mgr, [{"id": item["id"], "data": {}}])
        assert len(result["updated"]) == 1


class TestSearch:
    def test_search(self, tmp_storage, default_config):
        mgr = PerformanceMetricsManager(tmp_storage, default_config)
        mgr.create({"entity_id": "v", "entity_type": "v", "metric_name": "v", "metric_value": "v"})
        result = search_metrics(mgr, {"entity_id": "v"})
        assert len(result) == 1


class TestDuplicates:
    def test_find(self, tmp_storage, default_config):
        mgr = PerformanceMetricsManager(tmp_storage, default_config)
        mgr.create({"entity_id": "same", "entity_type": "same", "metric_name": "same", "metric_value": "same"})
        mgr.create({"entity_id": "same", "entity_type": "same", "metric_name": "same", "metric_value": "same"})
        result = find_duplicate_metrics(mgr, "entity_id")
        assert len(result) >= 1


class TestExport:
    def test_json_export(self, tmp_storage, default_config):
        mgr = PerformanceMetricsManager(tmp_storage, default_config)
        mgr.create({"entity_id": "v", "entity_type": "v", "metric_name": "v", "metric_value": "v"})
        result = export_metrics_report(mgr, "json")
        assert "v" in result

    def test_summary_export(self, tmp_storage, default_config):
        mgr = PerformanceMetricsManager(tmp_storage, default_config)
        mgr.create({"entity_id": "v", "entity_type": "v", "metric_name": "v", "metric_value": "v"})
        result = export_metrics_report(mgr, "summary")
        assert "Total" in result

    def test_invalid_format(self, tmp_storage, default_config):
        mgr = PerformanceMetricsManager(tmp_storage, default_config)
        with pytest.raises(ValidationError):
            export_metrics_report(mgr, "xml")


class TestCleanup:
    def test_cleanup(self, tmp_storage, default_config):
        mgr = PerformanceMetricsManager(tmp_storage, default_config)
        mgr.create(
            {"entity_id": "v", "entity_type": "v", "metric_name": "v", "metric_value": "v", "measured_at": "2020-01-01"}
        )
        result = cleanup_old_metrics(mgr, "2023-01-01")
        assert result["deleted"] == 1
