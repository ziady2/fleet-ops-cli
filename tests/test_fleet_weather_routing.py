"""Tests for fleet weather routing."""

import pytest

from fleet_ops.fleet_weather_routing import FleetWeatherRoutingManager
from fleet_ops.exceptions import NotFoundError, ValidationError


class TestFleetWeatherRouting:
    def test_create(self, tmp_storage, default_config):
        mgr = FleetWeatherRoutingManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "route_id": "R-001",
                "origin": "Chicago",
                "destination": "Denver",
            }
        )
        assert item["route_id"] == "R-001"
        assert "id" in item

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = FleetWeatherRoutingManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"route_id": "R-001"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = FleetWeatherRoutingManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "route_id": "R-001",
                "origin": "Chicago",
                "destination": "Denver",
            }
        )
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = FleetWeatherRoutingManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "route_id": "R-001",
                "origin": "Chicago",
                "destination": "Denver",
            }
        )
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = FleetWeatherRoutingManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(
                {
                    "route_id": "R" * 200,
                    "origin": "Chicago",
                    "destination": "Denver",
                }
            )

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = FleetWeatherRoutingManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = FleetWeatherRoutingManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = FleetWeatherRoutingManager(tmp_storage, default_config)
        mgr.create(
            {
                "route_id": "R-001",
                "origin": "Chicago",
                "destination": "Denver",
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_update_risk_level_not_found(self, tmp_storage, default_config):
        mgr = FleetWeatherRoutingManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.update_risk_level("fake-id", "high")
