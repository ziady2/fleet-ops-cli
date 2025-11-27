"""Tests for fleet payload optimization."""

import pytest

from fleet_ops.fleet_payload_optimization import FleetPayloadOptimizationManager
from fleet_ops.exceptions import NotFoundError, ValidationError


class TestFleetPayloadOptimization:
    def test_create(self, tmp_storage, default_config):
        mgr = FleetPayloadOptimizationManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "shipment_id": "SH-001",
                "vehicle_id": "V-001",
                "max_payload_kg": 5000.0,
            }
        )
        assert item["shipment_id"] == "SH-001"
        assert "id" in item

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = FleetPayloadOptimizationManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"shipment_id": "SH-001"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = FleetPayloadOptimizationManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "shipment_id": "SH-001",
                "vehicle_id": "V-001",
                "max_payload_kg": 5000.0,
            }
        )
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = FleetPayloadOptimizationManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "shipment_id": "SH-001",
                "vehicle_id": "V-001",
                "max_payload_kg": 5000.0,
            }
        )
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = FleetPayloadOptimizationManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(
                {
                    "shipment_id": "S" * 200,
                    "vehicle_id": "V-001",
                    "max_payload_kg": 5000.0,
                }
            )

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = FleetPayloadOptimizationManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = FleetPayloadOptimizationManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = FleetPayloadOptimizationManager(tmp_storage, default_config)
        mgr.create(
            {
                "shipment_id": "SH-001",
                "vehicle_id": "V-001",
                "max_payload_kg": 5000.0,
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_record_load_not_found(self, tmp_storage, default_config):
        mgr = FleetPayloadOptimizationManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.record_load("fake-id", 3000.0)
