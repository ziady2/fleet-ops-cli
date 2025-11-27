"""Tests for fleet_benchmarking."""

import pytest

from fleet_ops.fleet_benchmarking import FleetBenchmarkingManager
from fleet_ops.exceptions import NotFoundError, ValidationError


class TestFleetBenchmarking:
    def test_create(self, tmp_storage, default_config):
        mgr = FleetBenchmarkingManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "benchmark_name": "Fuel Efficiency",
                "category": "operations",
                "measurement_period": "Q4-2024",
            }
        )
        assert item["benchmark_name"] == "Fuel Efficiency"
        assert "id" in item
        assert "created_at" in item

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = FleetBenchmarkingManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"benchmark_name": "Fuel Efficiency"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = FleetBenchmarkingManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "benchmark_name": "Fuel Efficiency",
                "category": "operations",
                "measurement_period": "Q4-2024",
            }
        )
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = FleetBenchmarkingManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "benchmark_name": "Fuel Efficiency",
                "category": "operations",
                "measurement_period": "Q4-2024",
            }
        )
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = FleetBenchmarkingManager(tmp_storage, default_config)
        bad_data = {
            "benchmark_name": "Fuel Efficiency",
            "category": "operations",
            "measurement_period": "Q4-2024",
        }
        bad_data["benchmark_name"] = "X" * 500
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(bad_data)

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = FleetBenchmarkingManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = FleetBenchmarkingManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = FleetBenchmarkingManager(tmp_storage, default_config)
        mgr.create(
            {
                "benchmark_name": "Fuel Efficiency",
                "category": "operations",
                "measurement_period": "Q4-2024",
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_update_fleet_value_not_found(self, tmp_storage, default_config):
        mgr = FleetBenchmarkingManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.update_fleet_value("fake-id", 85.0)
