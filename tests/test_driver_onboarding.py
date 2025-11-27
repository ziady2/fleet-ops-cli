"""Tests for DriverOnboardingManager."""

import pytest

from fleet_ops.driver_onboarding import DriverOnboardingManager
from fleet_ops.exceptions import NotFoundError, ValidationError


class TestDriverOnboardingManager:
    def test_create(self, tmp_storage, default_config):
        mgr = DriverOnboardingManager(tmp_storage, default_config)
        item = mgr.create({"driver_name": "t-driver_n", "hire_date": "t-hire_dat", "position": "t-position"})
        assert "id" in item
        assert "created_at" in item

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = DriverOnboardingManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"driver_name": "x"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = DriverOnboardingManager(tmp_storage, default_config)
        item = mgr.create({"driver_name": "t-driver_n", "hire_date": "t-hire_dat", "position": "t-position"})
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = DriverOnboardingManager(tmp_storage, default_config)
        item = mgr.create({"driver_name": "t-driver_n", "hire_date": "t-hire_dat", "position": "t-position"})
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = DriverOnboardingManager(tmp_storage, default_config)
        data = {"driver_name": "t-driver_n", "hire_date": "t-hire_dat", "position": "t-position"}
        data["driver_name"] = "X" * 210
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(data)

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = DriverOnboardingManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_pagination(self, tmp_storage, default_config):
        mgr = DriverOnboardingManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = DriverOnboardingManager(tmp_storage, default_config)
        mgr.create({"driver_name": "t-driver_n", "hire_date": "t-hire_dat", "position": "t-position"})
        audits = tmp_storage.load("audit_log")
        assert len(audits) >= 1

    def test_complete_orientation_not_found(self, tmp_storage, default_config):
        mgr = DriverOnboardingManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.complete_orientation("fake-id")
