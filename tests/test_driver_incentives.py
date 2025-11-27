"""Tests for DriverIncentivesManager."""

import pytest

from fleet_ops.driver_incentives import DriverIncentivesManager
from fleet_ops.exceptions import NotFoundError, ValidationError


class TestDriverIncentivesManager:
    def test_create(self, tmp_storage, default_config):
        mgr = DriverIncentivesManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "driver_id": "test-driver_id",
                "incentive_type": "test-incentive_type",
                "program_name": "test-program_name",
            }
        )
        assert "id" in item
        assert "created_at" in item

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = DriverIncentivesManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"driver_id": "x"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = DriverIncentivesManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "driver_id": "test-driver_id",
                "incentive_type": "test-incentive_type",
                "program_name": "test-program_name",
            }
        )
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = DriverIncentivesManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "driver_id": "test-driver_id",
                "incentive_type": "test-incentive_type",
                "program_name": "test-program_name",
            }
        )
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = DriverIncentivesManager(tmp_storage, default_config)
        data = {
            "driver_id": "test-driver_id",
            "incentive_type": "test-incentive_type",
            "program_name": "test-program_name",
        }
        data["driver_id"] = "X" * 110
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(data)

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = DriverIncentivesManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = DriverIncentivesManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = DriverIncentivesManager(tmp_storage, default_config)
        mgr.create(
            {
                "driver_id": "test-driver_id",
                "incentive_type": "test-incentive_type",
                "program_name": "test-program_name",
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) >= 1
        assert audits[0]["action"] == "create"

    def test_access_denied(self, tmp_storage):
        mgr = DriverIncentivesManager(tmp_storage, {})
        from fleet_ops.exceptions import AuthenticationError

        with pytest.raises(AuthenticationError):
            mgr.create(
                {
                    "driver_id": "test-driver_id",
                    "incentive_type": "test-incentive_type",
                    "program_name": "test-program_name",
                }
            )

    def test_calculate_achievement(self, tmp_storage, default_config):
        mgr = DriverIncentivesManager(tmp_storage, default_config)
        mgr.create(
            {
                "driver_id": "test-driver_id",
                "incentive_type": "test-incentive_type",
                "program_name": "test-program_name",
            }
        )
        item = mgr.create(
            {
                "driver_id": "test-driver_id",
                "incentive_type": "test-incentive_type",
                "program_name": "test-program_name",
            }
        )
        result = mgr.calculate_achievement(item["id"])
        assert result is not None

    def test_award_bonus_not_found(self, tmp_storage, default_config):
        mgr = DriverIncentivesManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.award_bonus("fake-id", 500.0, "2025-06-01")
