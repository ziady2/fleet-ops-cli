"""Tests for fleet_operating_ratio."""

import pytest

from fleet_ops.fleet_operating_ratio import FleetOperatingRatioManager
from fleet_ops.exceptions import NotFoundError, ValidationError


class TestFleetOperatingRatio:
    def test_create(self, tmp_storage, default_config):
        mgr = FleetOperatingRatioManager(tmp_storage, default_config)
        result = mgr.create({"period": "2024-Q1", "revenue": 500000.0, "vehicle_count": 50})
        assert result["period"] == "2024-Q1"
        assert "id" in result
        assert "created_at" in result

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = FleetOperatingRatioManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"period": "X"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = FleetOperatingRatioManager(tmp_storage, default_config)
        item = mgr.create({"period": "2024-Q1", "revenue": 500000.0, "vehicle_count": 50})
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = FleetOperatingRatioManager(tmp_storage, default_config)
        item = mgr.create({"period": "2024-Q1", "revenue": 500000.0, "vehicle_count": 50})
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = FleetOperatingRatioManager(tmp_storage, default_config)
        bad_data = dict({"period": "2024-Q1", "revenue": 500000.0, "vehicle_count": 50})
        bad_data["period"] = "X" * 120
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(bad_data)

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = FleetOperatingRatioManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = FleetOperatingRatioManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = FleetOperatingRatioManager(tmp_storage, default_config)
        mgr.create({"period": "2024-Q1", "revenue": 500000.0, "vehicle_count": 50})
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_update_costs_not_found(self, tmp_storage, default_config):
        mgr = FleetOperatingRatioManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.update_costs("fake-id", {"fuel_cost": 50000.0})
