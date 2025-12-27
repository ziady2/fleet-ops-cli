import pytest

from fleet_ops.exceptions import (
    AuthenticationError,
    NotFoundError,
    ValidationError,
)
from fleet_ops.route_planning import RoutePlanningManager


class TestRoutePlanning:
    def test_create(self, tmp_storage, default_config):
        mgr = RoutePlanningManager(tmp_storage, default_config)
        r = mgr.create(
            {
                "name": "Route A",
                "origin": "NYC",
                "destination": "LA",
                "distance_km": 4500,
            }
        )
        assert r["name"] == "Route A"
        assert "id" in r
        assert "created_at" in r

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = RoutePlanningManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"name": "X"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = RoutePlanningManager(tmp_storage, default_config)
        r = mgr.create(
            {
                "name": "Route A",
                "origin": "NYC",
                "destination": "LA",
                "distance_km": 4500,
            }
        )
        with pytest.raises(ValueError, match="protected"):
            mgr.update(r["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = RoutePlanningManager(tmp_storage, default_config)
        r = mgr.create(
            {
                "name": "Route A",
                "origin": "NYC",
                "destination": "LA",
                "distance_km": 4500,
            }
        )
        with pytest.raises(ValueError, match="Unknown"):
            mgr.update(r["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = RoutePlanningManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(
                {
                    "name": "X" * 250,
                    "origin": "NYC",
                    "destination": "LA",
                    "distance_km": 4500,
                }
            )

    def test_optimize_route(self, tmp_storage, default_config):
        mgr = RoutePlanningManager(tmp_storage, default_config)
        r = mgr.create(
            {
                "name": "Route A",
                "origin": "NYC",
                "destination": "LA",
                "distance_km": 4500,
            }
        )
        result = mgr.optimize_route(r["id"], "fastest")
        assert result["optimization_type"] == "fastest"

    def test_optimize_route_not_found(self, tmp_storage, default_config):
        mgr = RoutePlanningManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.optimize_route("fake-id", "fastest")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = RoutePlanningManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = RoutePlanningManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = RoutePlanningManager(tmp_storage, default_config)
        mgr.create(
            {
                "name": "Route A",
                "origin": "NYC",
                "destination": "LA",
                "distance_km": 4500,
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_get(self, tmp_storage, default_config):
        mgr = RoutePlanningManager(tmp_storage, default_config)
        r = mgr.create(
            {
                "name": "Route A",
                "origin": "NYC",
                "destination": "LA",
                "distance_km": 4500,
            }
        )
        found = mgr.get(r["id"])
        assert found is not None
        assert found["id"] == r["id"]

    def test_get_not_found(self, tmp_storage, default_config):
        mgr = RoutePlanningManager(tmp_storage, default_config)
        assert mgr.get("nonexistent") is None

    def test_delete(self, tmp_storage, default_config):
        mgr = RoutePlanningManager(tmp_storage, default_config)
        r = mgr.create(
            {
                "name": "Route A",
                "origin": "NYC",
                "destination": "LA",
                "distance_km": 4500,
            }
        )
        assert mgr.delete(r["id"]) is True
        assert mgr.get(r["id"]) is None

    def test_access_denied(self, tmp_storage):
        mgr = RoutePlanningManager(tmp_storage, {})
        with pytest.raises(AuthenticationError):
            mgr.list_items()

    def test_list_items(self, tmp_storage, default_config):
        mgr = RoutePlanningManager(tmp_storage, default_config)
        mgr.create(
            {
                "name": "Route A",
                "origin": "NYC",
                "destination": "LA",
                "distance_km": 4500,
            }
        )
        items = mgr.list_items()
        assert len(items) == 1
