"""Tests for fleet_driver_scoring."""

import pytest

from fleet_ops.fleet_driver_scoring import FleetDriverScoringManager
from fleet_ops.exceptions import NotFoundError, ValidationError


class TestFleetDriverScoring:
    def test_create(self, tmp_storage, default_config):
        mgr = FleetDriverScoringManager(tmp_storage, default_config)
        result = mgr.create(
            {
                "driver_id": "DRV-001",
                "evaluation_period": "2024-Q1",
                "safety_score": 85.0,
                "fuel_efficiency_score": 78.0,
            }
        )
        assert result["driver_id"] == "DRV-001"
        assert "id" in result
        assert "created_at" in result

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = FleetDriverScoringManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"driver_id": "X"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = FleetDriverScoringManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "driver_id": "DRV-001",
                "evaluation_period": "2024-Q1",
                "safety_score": 85.0,
                "fuel_efficiency_score": 78.0,
            }
        )
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = FleetDriverScoringManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "driver_id": "DRV-001",
                "evaluation_period": "2024-Q1",
                "safety_score": 85.0,
                "fuel_efficiency_score": 78.0,
            }
        )
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = FleetDriverScoringManager(tmp_storage, default_config)
        bad_data = dict(
            {
                "driver_id": "DRV-001",
                "evaluation_period": "2024-Q1",
                "safety_score": 85.0,
                "fuel_efficiency_score": 78.0,
            }
        )
        bad_data["driver_id"] = "X" * 150
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(bad_data)

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = FleetDriverScoringManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = FleetDriverScoringManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = FleetDriverScoringManager(tmp_storage, default_config)
        mgr.create(
            {
                "driver_id": "DRV-001",
                "evaluation_period": "2024-Q1",
                "safety_score": 85.0,
                "fuel_efficiency_score": 78.0,
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_update_scores_not_found(self, tmp_storage, default_config):
        mgr = FleetDriverScoringManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.update_scores("fake-id", 90.0, 85.0)
