import pytest

from fleet_ops.exceptions import (
    AuthenticationError,
    NotFoundError,
    ValidationError,
)
from fleet_ops.route_optimization import RouteOptimizationManager


class TestRouteOptimization:
    def test_create(self, tmp_storage, default_config):
        mgr = RouteOptimizationManager(tmp_storage, default_config)
        o = mgr.create(
            {
                "route_id": "rt-001",
                "algorithm": "dijkstra",
                "original_distance_km": 500,
                "optimized_distance_km": 420,
            }
        )
        assert o["route_id"] == "rt-001"
        assert "id" in o
        assert "created_at" in o

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = RouteOptimizationManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"route_id": "X"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = RouteOptimizationManager(tmp_storage, default_config)
        o = mgr.create(
            {
                "route_id": "rt-001",
                "algorithm": "dijkstra",
                "original_distance_km": 500,
                "optimized_distance_km": 420,
            }
        )
        with pytest.raises(ValueError, match="protected"):
            mgr.update(o["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = RouteOptimizationManager(tmp_storage, default_config)
        o = mgr.create(
            {
                "route_id": "rt-001",
                "algorithm": "dijkstra",
                "original_distance_km": 500,
                "optimized_distance_km": 420,
            }
        )
        with pytest.raises(ValueError, match="Unknown"):
            mgr.update(o["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = RouteOptimizationManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(
                {
                    "route_id": "rt-001",
                    "algorithm": "X" * 150,
                    "original_distance_km": 500,
                    "optimized_distance_km": 420,
                }
            )

    def test_recalculate(self, tmp_storage, default_config):
        mgr = RouteOptimizationManager(tmp_storage, default_config)
        o = mgr.create(
            {
                "route_id": "rt-001",
                "algorithm": "dijkstra",
                "original_distance_km": 500,
                "optimized_distance_km": 420,
            }
        )
        result = mgr.recalculate(o["id"], "a_star")
        assert result["algorithm"] == "a_star"

    def test_recalculate_not_found(self, tmp_storage, default_config):
        mgr = RouteOptimizationManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.recalculate("fake-id", "a_star")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = RouteOptimizationManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = RouteOptimizationManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = RouteOptimizationManager(tmp_storage, default_config)
        mgr.create(
            {
                "route_id": "rt-001",
                "algorithm": "dijkstra",
                "original_distance_km": 500,
                "optimized_distance_km": 420,
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_get(self, tmp_storage, default_config):
        mgr = RouteOptimizationManager(tmp_storage, default_config)
        o = mgr.create(
            {
                "route_id": "rt-001",
                "algorithm": "dijkstra",
                "original_distance_km": 500,
                "optimized_distance_km": 420,
            }
        )
        found = mgr.get(o["id"])
        assert found is not None
        assert found["id"] == o["id"]

    def test_get_not_found(self, tmp_storage, default_config):
        mgr = RouteOptimizationManager(tmp_storage, default_config)
        assert mgr.get("nonexistent") is None

    def test_delete(self, tmp_storage, default_config):
        mgr = RouteOptimizationManager(tmp_storage, default_config)
        o = mgr.create(
            {
                "route_id": "rt-001",
                "algorithm": "dijkstra",
                "original_distance_km": 500,
                "optimized_distance_km": 420,
            }
        )
        assert mgr.delete(o["id"]) is True
        assert mgr.get(o["id"]) is None

    def test_access_denied(self, tmp_storage):
        mgr = RouteOptimizationManager(tmp_storage, {})
        with pytest.raises(AuthenticationError):
            mgr.list_items()

    def test_list_items(self, tmp_storage, default_config):
        mgr = RouteOptimizationManager(tmp_storage, default_config)
        mgr.create(
            {
                "route_id": "rt-001",
                "algorithm": "dijkstra",
                "original_distance_km": 500,
                "optimized_distance_km": 420,
            }
        )
        items = mgr.list_items()
        assert len(items) == 1
