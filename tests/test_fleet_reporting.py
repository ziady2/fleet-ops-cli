"""Tests for FleetReportingManager."""

import pytest

from fleet_ops.fleet_reporting import FleetReportingManager
from fleet_ops.exceptions import ValidationError


class TestFleetReportingManager:
    def test_create(self, tmp_storage, default_config):
        mgr = FleetReportingManager(tmp_storage, default_config)
        item = mgr.create(
            {"period": "test-period", "report_name": "test-report_name", "report_type": "test-report_type"}
        )
        assert "id" in item
        assert "created_at" in item

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = FleetReportingManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"period": "x"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = FleetReportingManager(tmp_storage, default_config)
        item = mgr.create(
            {"period": "test-period", "report_name": "test-report_name", "report_type": "test-report_type"}
        )
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = FleetReportingManager(tmp_storage, default_config)
        item = mgr.create(
            {"period": "test-period", "report_name": "test-report_name", "report_type": "test-report_type"}
        )
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = FleetReportingManager(tmp_storage, default_config)
        data = {"period": "test-period", "report_name": "test-report_name", "report_type": "test-report_type"}
        data["report_name"] = "X" * 210
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(data)

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = FleetReportingManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = FleetReportingManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = FleetReportingManager(tmp_storage, default_config)
        mgr.create({"period": "test-period", "report_name": "test-report_name", "report_type": "test-report_type"})
        audits = tmp_storage.load("audit_log")
        assert len(audits) >= 1
        assert audits[0]["action"] == "create"

    def test_access_denied(self, tmp_storage):
        mgr = FleetReportingManager(tmp_storage, {})
        from fleet_ops.exceptions import AuthenticationError

        with pytest.raises(AuthenticationError):
            mgr.create({"period": "test-period", "report_name": "test-report_name", "report_type": "test-report_type"})

    def test_cost_per_mile_trend(self, tmp_storage, default_config):
        mgr = FleetReportingManager(tmp_storage, default_config)
        mgr.create({"period": "test-period", "report_name": "test-report_name", "report_type": "test-report_type"})
        result = mgr.cost_per_mile_trend()
        assert result is not None
