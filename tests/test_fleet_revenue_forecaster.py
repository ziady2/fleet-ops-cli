"""Tests for fleet_revenue_forecaster."""

import pytest

from fleet_ops.fleet_revenue_forecaster import FleetRevenueForecasterManager
from fleet_ops.exceptions import NotFoundError, ValidationError


class TestFleetRevenueForecaster:
    def test_create(self, tmp_storage, default_config):
        mgr = FleetRevenueForecasterManager(tmp_storage, default_config)
        result = mgr.create({"period": "2024-Q1", "revenue": 150000.0, "cost": 120000.0, "vehicle_count": 25})
        assert result["period"] == "2024-Q1"
        assert "id" in result
        assert "created_at" in result

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = FleetRevenueForecasterManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"period": "X"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = FleetRevenueForecasterManager(tmp_storage, default_config)
        item = mgr.create({"period": "2024-Q1", "revenue": 150000.0, "cost": 120000.0, "vehicle_count": 25})
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = FleetRevenueForecasterManager(tmp_storage, default_config)
        item = mgr.create({"period": "2024-Q1", "revenue": 150000.0, "cost": 120000.0, "vehicle_count": 25})
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = FleetRevenueForecasterManager(tmp_storage, default_config)
        bad_data = dict({"period": "2024-Q1", "revenue": 150000.0, "cost": 120000.0, "vehicle_count": 25})
        bad_data["period"] = "X" * 120
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(bad_data)

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = FleetRevenueForecasterManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = FleetRevenueForecasterManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = FleetRevenueForecasterManager(tmp_storage, default_config)
        mgr.create({"period": "2024-Q1", "revenue": 150000.0, "cost": 120000.0, "vehicle_count": 25})
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_record_actuals_not_found(self, tmp_storage, default_config):
        mgr = FleetRevenueForecasterManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.record_actuals("fake-id", 160000.0)
