"""Tests for driver_performance module."""

import pytest

from fleet_ops.driver_performance import DriverPerformanceManager
from fleet_ops.exceptions import NotFoundError, ValidationError


class TestDriverPerformanceManager:
    def test_create(self, tmp_storage, default_config):
        mgr = DriverPerformanceManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "driver_id": "drv-01",
                "evaluation_period": "2024-Q1",
                "evaluator_name": "Mgr Smith",
            }
        )
        assert "id" in item
        assert "created_at" in item

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = DriverPerformanceManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = DriverPerformanceManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "driver_id": "drv-01",
                "evaluation_period": "2024-Q1",
                "evaluator_name": "Mgr Smith",
            }
        )
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = DriverPerformanceManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "driver_id": "drv-01",
                "evaluation_period": "2024-Q1",
                "evaluator_name": "Mgr Smith",
            }
        )
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = DriverPerformanceManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(
                {
                    "driver_id": "X" * 200,
                    "evaluation_period": "2024-Q1",
                    "evaluator_name": "Mgr Smith",
                }
            )

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = DriverPerformanceManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_pagination(self, tmp_storage, default_config):
        mgr = DriverPerformanceManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = DriverPerformanceManager(tmp_storage, default_config)
        mgr.create(
            {
                "driver_id": "drv-01",
                "evaluation_period": "2024-Q1",
                "evaluator_name": "Mgr Smith",
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_update_evaluation_not_found(self, tmp_storage, default_config):
        mgr = DriverPerformanceManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.update_evaluation("fake-id", 85.0, "good")
