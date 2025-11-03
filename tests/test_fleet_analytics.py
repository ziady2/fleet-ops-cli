"""Tests for fleet_analytics module."""

import pytest

from fleet_ops.exceptions import ValidationError
from fleet_ops.fleet_analytics import FleetAnalyticsManager


class TestFleetAnalyticsManager:
    def test_create(self, tmp_storage, default_config):
        mgr = FleetAnalyticsManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "metric_name": "fuel_cost",
                "metric_type": "financial",
                "period": "2024-Q1",
            }
        )
        assert "id" in item
        assert "created_at" in item

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = FleetAnalyticsManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = FleetAnalyticsManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "metric_name": "fuel_cost",
                "metric_type": "financial",
                "period": "2024-Q1",
            }
        )
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = FleetAnalyticsManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "metric_name": "fuel_cost",
                "metric_type": "financial",
                "period": "2024-Q1",
            }
        )
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = FleetAnalyticsManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(
                {
                    "metric_name": "X" * 300,
                    "metric_type": "financial",
                    "period": "2024-Q1",
                }
            )

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = FleetAnalyticsManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_pagination(self, tmp_storage, default_config):
        mgr = FleetAnalyticsManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = FleetAnalyticsManager(tmp_storage, default_config)
        mgr.create(
            {
                "metric_name": "fuel_cost",
                "metric_type": "financial",
                "period": "2024-Q1",
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_kpi_dashboard_empty(self, tmp_storage, default_config):
        mgr = FleetAnalyticsManager(tmp_storage, default_config)
        result = mgr.kpi_dashboard()
        assert result["total_kpis"] == 0
