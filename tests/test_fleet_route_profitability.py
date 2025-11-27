"""Tests for fleet_route_profitability."""

import pytest

from fleet_ops.fleet_route_profitability import FleetRouteProfitabilityManager
from fleet_ops.exceptions import NotFoundError, ValidationError


class TestFleetRouteProfitability:
    def test_create(self, tmp_storage, default_config):
        mgr = FleetRouteProfitabilityManager(tmp_storage, default_config)
        result = mgr.create(
            {"route_name": "NYC-Boston", "origin": "New York", "destination": "Boston", "distance_km": 350.0}
        )
        assert result["route_name"] == "NYC-Boston"
        assert "id" in result
        assert "created_at" in result

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = FleetRouteProfitabilityManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"route_name": "X"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = FleetRouteProfitabilityManager(tmp_storage, default_config)
        item = mgr.create(
            {"route_name": "NYC-Boston", "origin": "New York", "destination": "Boston", "distance_km": 350.0}
        )
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = FleetRouteProfitabilityManager(tmp_storage, default_config)
        item = mgr.create(
            {"route_name": "NYC-Boston", "origin": "New York", "destination": "Boston", "distance_km": 350.0}
        )
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = FleetRouteProfitabilityManager(tmp_storage, default_config)
        bad_data = dict(
            {"route_name": "NYC-Boston", "origin": "New York", "destination": "Boston", "distance_km": 350.0}
        )
        bad_data["route_name"] = "X" * 300
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(bad_data)

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = FleetRouteProfitabilityManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = FleetRouteProfitabilityManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = FleetRouteProfitabilityManager(tmp_storage, default_config)
        mgr.create({"route_name": "NYC-Boston", "origin": "New York", "destination": "Boston", "distance_km": 350.0})
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_update_financials_not_found(self, tmp_storage, default_config):
        mgr = FleetRouteProfitabilityManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.update_financials("fake-id", 5000.0, 800.0)
