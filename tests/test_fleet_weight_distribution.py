"""Tests for fleet_weight_distribution."""

import pytest

from fleet_ops.fleet_weight_distribution import FleetWeightDistributionManager
from fleet_ops.exceptions import NotFoundError, ValidationError


class TestFleetWeightDistribution:
    def test_create(self, tmp_storage, default_config):
        mgr = FleetWeightDistributionManager(tmp_storage, default_config)
        result = mgr.create(
            {"vehicle_id": "VH-001", "total_payload_kg": 15000.0, "front_axle_kg": 5000.0, "rear_axle_kg": 10000.0}
        )
        assert result["vehicle_id"] == "VH-001"
        assert "id" in result
        assert "created_at" in result

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = FleetWeightDistributionManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"vehicle_id": "X"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = FleetWeightDistributionManager(tmp_storage, default_config)
        item = mgr.create(
            {"vehicle_id": "VH-001", "total_payload_kg": 15000.0, "front_axle_kg": 5000.0, "rear_axle_kg": 10000.0}
        )
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = FleetWeightDistributionManager(tmp_storage, default_config)
        item = mgr.create(
            {"vehicle_id": "VH-001", "total_payload_kg": 15000.0, "front_axle_kg": 5000.0, "rear_axle_kg": 10000.0}
        )
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = FleetWeightDistributionManager(tmp_storage, default_config)
        bad_data = dict(
            {"vehicle_id": "VH-001", "total_payload_kg": 15000.0, "front_axle_kg": 5000.0, "rear_axle_kg": 10000.0}
        )
        bad_data["vehicle_id"] = "X" * 150
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(bad_data)

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = FleetWeightDistributionManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = FleetWeightDistributionManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = FleetWeightDistributionManager(tmp_storage, default_config)
        mgr.create(
            {"vehicle_id": "VH-001", "total_payload_kg": 15000.0, "front_axle_kg": 5000.0, "rear_axle_kg": 10000.0}
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_verify_load_not_found(self, tmp_storage, default_config):
        mgr = FleetWeightDistributionManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.verify_load("fake-id", 14500.0)
