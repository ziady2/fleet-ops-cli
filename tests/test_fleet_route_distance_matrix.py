"""Tests for fleet_route_distance_matrix."""

import pytest

from fleet_ops.exceptions import NotFoundError, ValidationError
from fleet_ops.fleet_route_distance_matrix import FleetRouteDistanceMatrixManager


class TestFleetRouteDistanceMatrix:
    def test_create(self, tmp_storage, default_config):
        mgr = FleetRouteDistanceMatrixManager(tmp_storage, default_config)
        result = mgr.create(
            {
                "origin_name": "Cairo",
                "origin_lat": 30.0444,
                "origin_lng": 31.2357,
                "dest_name": "Alexandria",
                "dest_lat": 31.2001,
                "dest_lng": 29.9187,
            }
        )
        assert result["origin_name"] == "Cairo"
        assert "id" in result
        assert "created_at" in result

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = FleetRouteDistanceMatrixManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"origin_name": "X"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = FleetRouteDistanceMatrixManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "origin_name": "Cairo",
                "origin_lat": 30.0444,
                "origin_lng": 31.2357,
                "dest_name": "Alexandria",
                "dest_lat": 31.2001,
                "dest_lng": 29.9187,
            }
        )
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = FleetRouteDistanceMatrixManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "origin_name": "Cairo",
                "origin_lat": 30.0444,
                "origin_lng": 31.2357,
                "dest_name": "Alexandria",
                "dest_lat": 31.2001,
                "dest_lng": 29.9187,
            }
        )
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = FleetRouteDistanceMatrixManager(tmp_storage, default_config)
        bad_data = dict(
            {
                "origin_name": "Cairo",
                "origin_lat": 30.0444,
                "origin_lng": 31.2357,
                "dest_name": "Alexandria",
                "dest_lat": 31.2001,
                "dest_lng": 29.9187,
            }
        )
        bad_data["origin_name"] = "X" * 300
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(bad_data)

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = FleetRouteDistanceMatrixManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = FleetRouteDistanceMatrixManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = FleetRouteDistanceMatrixManager(tmp_storage, default_config)
        mgr.create(
            {
                "origin_name": "Cairo",
                "origin_lat": 30.0444,
                "origin_lng": 31.2357,
                "dest_name": "Alexandria",
                "dest_lat": 31.2001,
                "dest_lng": 29.9187,
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_update_road_distance_not_found(self, tmp_storage, default_config):
        mgr = FleetRouteDistanceMatrixManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.update_road_distance("fake-id", 220.0)
