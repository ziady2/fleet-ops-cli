"""Tests for route optimization workflows."""

import pytest

from fleet_ops.exceptions import NotFoundError, ValidationError
from fleet_ops.route_optimization import RouteOptimizationManager
from fleet_ops.route_optimization_workflows import (
    archive_optimization,
    batch_create_optimizations,
    bulk_update_optimizations,
    cleanup_old_optimizations,
    export_optimizations_report,
    find_duplicate_optimizations,
    restore_optimization,
    search_optimizations,
)


class TestBatchCreate:
    def test_success(self, tmp_storage, default_config):
        mgr = RouteOptimizationManager(tmp_storage, default_config)
        items = [
            {"algorithm": "val0", "optimized_distance_km": "val1", "original_distance_km": "val2", "route_id": "val3"},
            {
                "algorithm": "val0b",
                "optimized_distance_km": "val1b",
                "original_distance_km": "val2b",
                "route_id": "val3b",
            },
        ]
        result = batch_create_optimizations(mgr, items)
        assert len(result["created"]) == 2
        assert result["errors"] == []

    def test_partial_failure(self, tmp_storage, default_config):
        mgr = RouteOptimizationManager(tmp_storage, default_config)
        items = [
            {"algorithm": "val", "optimized_distance_km": "val", "original_distance_km": "val", "route_id": "val"},
            {},
        ]
        result = batch_create_optimizations(mgr, items)
        assert len(result["created"]) == 1
        assert len(result["errors"]) == 1


class TestArchiveRestore:
    def test_archive(self, tmp_storage, default_config):
        mgr = RouteOptimizationManager(tmp_storage, default_config)
        item = mgr.create(
            {"algorithm": "v", "optimized_distance_km": "v", "original_distance_km": "v", "route_id": "v"}
        )
        result = archive_optimization(mgr, item["id"], reason="test")
        assert result["archived"] is True

    def test_archive_not_found(self, tmp_storage, default_config):
        mgr = RouteOptimizationManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            archive_optimization(mgr, "nonexistent")

    def test_restore(self, tmp_storage, default_config):
        mgr = RouteOptimizationManager(tmp_storage, default_config)
        item = mgr.create(
            {"algorithm": "v", "optimized_distance_km": "v", "original_distance_km": "v", "route_id": "v"}
        )
        archive_optimization(mgr, item["id"])
        result = restore_optimization(mgr, item["id"])
        assert result["archived"] is False

    def test_restore_not_archived(self, tmp_storage, default_config):
        mgr = RouteOptimizationManager(tmp_storage, default_config)
        item = mgr.create(
            {"algorithm": "v", "optimized_distance_km": "v", "original_distance_km": "v", "route_id": "v"}
        )
        with pytest.raises(ValidationError):
            restore_optimization(mgr, item["id"])


class TestBulkUpdate:
    def test_bulk(self, tmp_storage, default_config):
        mgr = RouteOptimizationManager(tmp_storage, default_config)
        item = mgr.create(
            {"algorithm": "v", "optimized_distance_km": "v", "original_distance_km": "v", "route_id": "v"}
        )
        result = bulk_update_optimizations(mgr, [{"id": item["id"], "data": {}}])
        assert len(result["updated"]) == 1


class TestSearch:
    def test_search(self, tmp_storage, default_config):
        mgr = RouteOptimizationManager(tmp_storage, default_config)
        mgr.create({"algorithm": "v", "optimized_distance_km": "v", "original_distance_km": "v", "route_id": "v"})
        result = search_optimizations(mgr, {"algorithm": "v"})
        assert len(result) == 1


class TestDuplicates:
    def test_find(self, tmp_storage, default_config):
        mgr = RouteOptimizationManager(tmp_storage, default_config)
        mgr.create(
            {"algorithm": "same", "optimized_distance_km": "same", "original_distance_km": "same", "route_id": "same"}
        )
        mgr.create(
            {"algorithm": "same", "optimized_distance_km": "same", "original_distance_km": "same", "route_id": "same"}
        )
        result = find_duplicate_optimizations(mgr, "algorithm")
        assert len(result) >= 1


class TestExport:
    def test_json_export(self, tmp_storage, default_config):
        mgr = RouteOptimizationManager(tmp_storage, default_config)
        mgr.create({"algorithm": "v", "optimized_distance_km": "v", "original_distance_km": "v", "route_id": "v"})
        result = export_optimizations_report(mgr, "json")
        assert "v" in result

    def test_summary_export(self, tmp_storage, default_config):
        mgr = RouteOptimizationManager(tmp_storage, default_config)
        mgr.create({"algorithm": "v", "optimized_distance_km": "v", "original_distance_km": "v", "route_id": "v"})
        result = export_optimizations_report(mgr, "summary")
        assert "Total" in result

    def test_invalid_format(self, tmp_storage, default_config):
        mgr = RouteOptimizationManager(tmp_storage, default_config)
        with pytest.raises(ValidationError):
            export_optimizations_report(mgr, "xml")


class TestCleanup:
    def test_cleanup(self, tmp_storage, default_config):
        mgr = RouteOptimizationManager(tmp_storage, default_config)
        mgr.create(
            {
                "algorithm": "v",
                "optimized_distance_km": "v",
                "original_distance_km": "v",
                "route_id": "v",
                "computed_at": "2020-01-01",
            }
        )
        result = cleanup_old_optimizations(mgr, "2023-01-01")
        assert result["deleted"] == 1
