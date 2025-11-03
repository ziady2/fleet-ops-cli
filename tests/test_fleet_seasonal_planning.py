"""Tests for fleet seasonal planning."""

import pytest

from fleet_ops.exceptions import NotFoundError, ValidationError
from fleet_ops.fleet_seasonal_planning import FleetSeasonalPlanningManager


class TestFleetSeasonalPlanning:
    def test_create(self, tmp_storage, default_config):
        mgr = FleetSeasonalPlanningManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "season": "winter",
                "region": "Northeast",
                "planning_year": "2024",
            }
        )
        assert item["season"] == "winter"
        assert "id" in item

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = FleetSeasonalPlanningManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"season": "winter"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = FleetSeasonalPlanningManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "season": "winter",
                "region": "Northeast",
                "planning_year": "2024",
            }
        )
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = FleetSeasonalPlanningManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "season": "winter",
                "region": "Northeast",
                "planning_year": "2024",
            }
        )
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = FleetSeasonalPlanningManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(
                {
                    "season": "S" * 100,
                    "region": "Northeast",
                    "planning_year": "2024",
                }
            )

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = FleetSeasonalPlanningManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = FleetSeasonalPlanningManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = FleetSeasonalPlanningManager(tmp_storage, default_config)
        mgr.create(
            {
                "season": "winter",
                "region": "Northeast",
                "planning_year": "2024",
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_update_actual_demand_not_found(self, tmp_storage, default_config):
        mgr = FleetSeasonalPlanningManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.update_actual_demand("fake-id", 500.0)
