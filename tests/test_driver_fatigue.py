"""Tests for driver_fatigue module."""

import pytest

from fleet_ops.driver_fatigue import DriverFatigueManager
from fleet_ops.exceptions import NotFoundError, ValidationError


class TestDriverFatigueManager:
    def test_create(self, tmp_storage, default_config):
        mgr = DriverFatigueManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "driver_id": "drv-01",
                "monitoring_date": "2024-01-15",
                "shift_start_time": "08:00",
            }
        )
        assert "id" in item
        assert "created_at" in item

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = DriverFatigueManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = DriverFatigueManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "driver_id": "drv-01",
                "monitoring_date": "2024-01-15",
                "shift_start_time": "08:00",
            }
        )
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = DriverFatigueManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "driver_id": "drv-01",
                "monitoring_date": "2024-01-15",
                "shift_start_time": "08:00",
            }
        )
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = DriverFatigueManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(
                {
                    "driver_id": "X" * 200,
                    "monitoring_date": "2024-01-15",
                    "shift_start_time": "08:00",
                }
            )

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = DriverFatigueManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_pagination(self, tmp_storage, default_config):
        mgr = DriverFatigueManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = DriverFatigueManager(tmp_storage, default_config)
        mgr.create(
            {
                "driver_id": "drv-01",
                "monitoring_date": "2024-01-15",
                "shift_start_time": "08:00",
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_record_alert_not_found(self, tmp_storage, default_config):
        mgr = DriverFatigueManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.record_alert("fake-id", "test reason")
