"""Tests for EnvironmentalReportingManager."""

import pytest

from fleet_ops.environmental_reporting import EnvironmentalReportingManager
from fleet_ops.exceptions import ValidationError


class TestEnvironmentalReportingManager:
    def test_create(self, tmp_storage, default_config):
        mgr = EnvironmentalReportingManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "report_type": "test-report_type",
                "reporting_period": "test-reporting_period",
                "vehicle_id": "test-vehicle_id",
            }
        )
        assert "id" in item
        assert "created_at" in item

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = EnvironmentalReportingManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"report_type": "x"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = EnvironmentalReportingManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "report_type": "test-report_type",
                "reporting_period": "test-reporting_period",
                "vehicle_id": "test-vehicle_id",
            }
        )
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = EnvironmentalReportingManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "report_type": "test-report_type",
                "reporting_period": "test-reporting_period",
                "vehicle_id": "test-vehicle_id",
            }
        )
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = EnvironmentalReportingManager(tmp_storage, default_config)
        data = {
            "report_type": "test-report_type",
            "reporting_period": "test-reporting_period",
            "vehicle_id": "test-vehicle_id",
        }
        data["report_type"] = "X" * 110
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(data)

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = EnvironmentalReportingManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = EnvironmentalReportingManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = EnvironmentalReportingManager(tmp_storage, default_config)
        mgr.create(
            {
                "report_type": "test-report_type",
                "reporting_period": "test-reporting_period",
                "vehicle_id": "test-vehicle_id",
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) >= 1
        assert audits[0]["action"] == "create"

    def test_access_denied(self, tmp_storage):
        mgr = EnvironmentalReportingManager(tmp_storage, {})
        from fleet_ops.exceptions import AuthenticationError

        with pytest.raises(AuthenticationError):
            mgr.create(
                {
                    "report_type": "test-report_type",
                    "reporting_period": "test-reporting_period",
                    "vehicle_id": "test-vehicle_id",
                }
            )

    def test_carbon_footprint_summary(self, tmp_storage, default_config):
        mgr = EnvironmentalReportingManager(tmp_storage, default_config)
        mgr.create(
            {
                "report_type": "test-report_type",
                "reporting_period": "test-reporting_period",
                "vehicle_id": "test-vehicle_id",
            }
        )
        result = mgr.carbon_footprint_summary()
        assert result is not None
