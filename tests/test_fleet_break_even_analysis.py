"""Tests for fleet_break_even_analysis."""

import pytest

from fleet_ops.fleet_break_even_analysis import FleetBreakEvenAnalysisManager
from fleet_ops.exceptions import NotFoundError, ValidationError


class TestFleetBreakEvenAnalysis:
    def test_create(self, tmp_storage, default_config):
        mgr = FleetBreakEvenAnalysisManager(tmp_storage, default_config)
        result = mgr.create(
            {
                "scenario_name": "Base Scenario",
                "fixed_costs_monthly": 50000.0,
                "variable_cost_per_trip": 120.0,
                "revenue_per_trip": 250.0,
                "fleet_size": 20,
            }
        )
        assert result["scenario_name"] == "Base Scenario"
        assert "id" in result
        assert "created_at" in result

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = FleetBreakEvenAnalysisManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"scenario_name": "X"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = FleetBreakEvenAnalysisManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "scenario_name": "Test",
                "fixed_costs_monthly": 50000.0,
                "variable_cost_per_trip": 120.0,
                "revenue_per_trip": 250.0,
                "fleet_size": 20,
            }
        )
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = FleetBreakEvenAnalysisManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "scenario_name": "Test",
                "fixed_costs_monthly": 50000.0,
                "variable_cost_per_trip": 120.0,
                "revenue_per_trip": 250.0,
                "fleet_size": 20,
            }
        )
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = FleetBreakEvenAnalysisManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(
                {
                    "scenario_name": "X" * 300,
                    "fixed_costs_monthly": 50000.0,
                    "variable_cost_per_trip": 120.0,
                    "revenue_per_trip": 250.0,
                    "fleet_size": 20,
                }
            )

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = FleetBreakEvenAnalysisManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = FleetBreakEvenAnalysisManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = FleetBreakEvenAnalysisManager(tmp_storage, default_config)
        mgr.create(
            {
                "scenario_name": "Test",
                "fixed_costs_monthly": 50000.0,
                "variable_cost_per_trip": 120.0,
                "revenue_per_trip": 250.0,
                "fleet_size": 20,
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_update_costs_not_found(self, tmp_storage, default_config):
        mgr = FleetBreakEvenAnalysisManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.update_costs("fake-id", 60000.0, 130.0)
