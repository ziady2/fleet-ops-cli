"""Tests for route planning workflows."""

import pytest

from fleet_ops.exceptions import NotFoundError, ValidationError
from fleet_ops.route_planning import RoutePlanningManager
from fleet_ops.route_planning_workflows import (
    archive_route,
    batch_create_routes,
    bulk_update_routes,
    cleanup_old_routes,
    export_routes_report,
    find_duplicate_routes,
    restore_route,
    search_routes,
)


class TestBatchCreate:
    def test_success(self, tmp_storage, default_config):
        mgr = RoutePlanningManager(tmp_storage, default_config)
        items = [
            {"destination": "val0", "distance_km": "val1", "name": "val2", "origin": "val3"},
            {"destination": "val0b", "distance_km": "val1b", "name": "val2b", "origin": "val3b"},
        ]
        result = batch_create_routes(mgr, items)
        assert len(result["created"]) == 2
        assert result["errors"] == []

    def test_partial_failure(self, tmp_storage, default_config):
        mgr = RoutePlanningManager(tmp_storage, default_config)
        items = [{"destination": "val", "distance_km": "val", "name": "val", "origin": "val"}, {}]
        result = batch_create_routes(mgr, items)
        assert len(result["created"]) == 1
        assert len(result["errors"]) == 1


class TestArchiveRestore:
    def test_archive(self, tmp_storage, default_config):
        mgr = RoutePlanningManager(tmp_storage, default_config)
        item = mgr.create({"destination": "v", "distance_km": "v", "name": "v", "origin": "v"})
        result = archive_route(mgr, item["id"], reason="test")
        assert result["archived"] is True

    def test_archive_not_found(self, tmp_storage, default_config):
        mgr = RoutePlanningManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            archive_route(mgr, "nonexistent")

    def test_restore(self, tmp_storage, default_config):
        mgr = RoutePlanningManager(tmp_storage, default_config)
        item = mgr.create({"destination": "v", "distance_km": "v", "name": "v", "origin": "v"})
        archive_route(mgr, item["id"])
        result = restore_route(mgr, item["id"])
        assert result["archived"] is False

    def test_restore_not_archived(self, tmp_storage, default_config):
        mgr = RoutePlanningManager(tmp_storage, default_config)
        item = mgr.create({"destination": "v", "distance_km": "v", "name": "v", "origin": "v"})
        with pytest.raises(ValidationError):
            restore_route(mgr, item["id"])


class TestBulkUpdate:
    def test_bulk(self, tmp_storage, default_config):
        mgr = RoutePlanningManager(tmp_storage, default_config)
        item = mgr.create({"destination": "v", "distance_km": "v", "name": "v", "origin": "v"})
        result = bulk_update_routes(mgr, [{"id": item["id"], "data": {}}])
        assert len(result["updated"]) == 1


class TestSearch:
    def test_search(self, tmp_storage, default_config):
        mgr = RoutePlanningManager(tmp_storage, default_config)
        mgr.create({"destination": "v", "distance_km": "v", "name": "v", "origin": "v"})
        result = search_routes(mgr, {"destination": "v"})
        assert len(result) == 1


class TestDuplicates:
    def test_find(self, tmp_storage, default_config):
        mgr = RoutePlanningManager(tmp_storage, default_config)
        mgr.create({"destination": "same", "distance_km": "same", "name": "same", "origin": "same"})
        mgr.create({"destination": "same", "distance_km": "same", "name": "same", "origin": "same"})
        result = find_duplicate_routes(mgr, "destination")
        assert len(result) >= 1


class TestExport:
    def test_json_export(self, tmp_storage, default_config):
        mgr = RoutePlanningManager(tmp_storage, default_config)
        mgr.create({"destination": "v", "distance_km": "v", "name": "v", "origin": "v"})
        result = export_routes_report(mgr, "json")
        assert "v" in result

    def test_summary_export(self, tmp_storage, default_config):
        mgr = RoutePlanningManager(tmp_storage, default_config)
        mgr.create({"destination": "v", "distance_km": "v", "name": "v", "origin": "v"})
        result = export_routes_report(mgr, "summary")
        assert "Total" in result

    def test_invalid_format(self, tmp_storage, default_config):
        mgr = RoutePlanningManager(tmp_storage, default_config)
        with pytest.raises(ValidationError):
            export_routes_report(mgr, "xml")


class TestCleanup:
    def test_cleanup(self, tmp_storage, default_config):
        mgr = RoutePlanningManager(tmp_storage, default_config)
        mgr.create({"destination": "v", "distance_km": "v", "name": "v", "origin": "v", "planned_date": "2020-01-01"})
        result = cleanup_old_routes(mgr, "2023-01-01")
        assert result["deleted"] == 1
