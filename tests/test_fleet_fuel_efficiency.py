"""Tests for fleet_fuel_efficiency."""

import pytest

from fleet_ops.fleet_fuel_efficiency import FleetFuelEfficiencyManager
from fleet_ops.exceptions import NotFoundError, ValidationError


class TestFleetFuelEfficiency:
    def test_create(self, tmp_storage, default_config):
        mgr = FleetFuelEfficiencyManager(tmp_storage, default_config)
        result = mgr.create(
            {"vehicle_id": "VH-001", "distance_km": 500.0, "fuel_liters": 45.0, "trip_date": "2024-01-15"}
        )
        assert result["vehicle_id"] == "VH-001"
        assert "id" in result
        assert "created_at" in result

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = FleetFuelEfficiencyManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"vehicle_id": "X"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = FleetFuelEfficiencyManager(tmp_storage, default_config)
        item = mgr.create(
            {"vehicle_id": "VH-001", "distance_km": 500.0, "fuel_liters": 45.0, "trip_date": "2024-01-15"}
        )
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = FleetFuelEfficiencyManager(tmp_storage, default_config)
        item = mgr.create(
            {"vehicle_id": "VH-001", "distance_km": 500.0, "fuel_liters": 45.0, "trip_date": "2024-01-15"}
        )
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = FleetFuelEfficiencyManager(tmp_storage, default_config)
        bad_data = dict({"vehicle_id": "VH-001", "distance_km": 500.0, "fuel_liters": 45.0, "trip_date": "2024-01-15"})
        bad_data["vehicle_id"] = "X" * 150
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(bad_data)

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = FleetFuelEfficiencyManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = FleetFuelEfficiencyManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = FleetFuelEfficiencyManager(tmp_storage, default_config)
        mgr.create({"vehicle_id": "VH-001", "distance_km": 500.0, "fuel_liters": 45.0, "trip_date": "2024-01-15"})
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_record_refuel_not_found(self, tmp_storage, default_config):
        mgr = FleetFuelEfficiencyManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.record_refuel("fake-id", 85.0)
