"""Tests for FuelOptimizationManager."""

import pytest

from fleet_ops.exceptions import NotFoundError, ValidationError
from fleet_ops.fuel_optimization import FuelOptimizationManager


class TestFuelOptimizationManager:
    def test_create(self, tmp_storage, default_config):
        mgr = FuelOptimizationManager(tmp_storage, default_config)
        item = mgr.create({"baseline_mpg": "t-baseline", "optimization_type": "t-optimiza", "vehicle_id": "t-vehicle_"})
        assert "id" in item
        assert "created_at" in item

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = FuelOptimizationManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"baseline_mpg": "x"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = FuelOptimizationManager(tmp_storage, default_config)
        item = mgr.create({"baseline_mpg": "t-baseline", "optimization_type": "t-optimiza", "vehicle_id": "t-vehicle_"})
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = FuelOptimizationManager(tmp_storage, default_config)
        item = mgr.create({"baseline_mpg": "t-baseline", "optimization_type": "t-optimiza", "vehicle_id": "t-vehicle_"})
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = FuelOptimizationManager(tmp_storage, default_config)
        data = {"baseline_mpg": "t-baseline", "optimization_type": "t-optimiza", "vehicle_id": "t-vehicle_"}
        data["vehicle_id"] = "X" * 110
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(data)

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = FuelOptimizationManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_pagination(self, tmp_storage, default_config):
        mgr = FuelOptimizationManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = FuelOptimizationManager(tmp_storage, default_config)
        mgr.create({"baseline_mpg": "t-baseline", "optimization_type": "t-optimiza", "vehicle_id": "t-vehicle_"})
        audits = tmp_storage.load("audit_log")
        assert len(audits) >= 1

    def test_set_target_mpg_not_found(self, tmp_storage, default_config):
        mgr = FuelOptimizationManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.set_target_mpg("fake-id", 15.0)
