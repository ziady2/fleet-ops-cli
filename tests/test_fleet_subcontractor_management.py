"""Tests for fleet_subcontractor_management."""

import pytest

from fleet_ops.fleet_subcontractor_management import FleetSubcontractorManagementManager
from fleet_ops.exceptions import NotFoundError, ValidationError


class TestFleetSubcontractorManagement:
    def test_create(self, tmp_storage, default_config):
        mgr = FleetSubcontractorManagementManager(tmp_storage, default_config)
        result = mgr.create(
            {
                "company_name": "FastFix Ltd",
                "contact_person": "Jane Doe",
                "service_type": "tire_replacement",
                "hourly_rate": 85.0,
            }
        )
        assert result["company_name"] == "FastFix Ltd"
        assert "id" in result
        assert "created_at" in result

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = FleetSubcontractorManagementManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"company_name": "X"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = FleetSubcontractorManagementManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "company_name": "FastFix Ltd",
                "contact_person": "Jane Doe",
                "service_type": "tire_replacement",
                "hourly_rate": 85.0,
            }
        )
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = FleetSubcontractorManagementManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "company_name": "FastFix Ltd",
                "contact_person": "Jane Doe",
                "service_type": "tire_replacement",
                "hourly_rate": 85.0,
            }
        )
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = FleetSubcontractorManagementManager(tmp_storage, default_config)
        bad_data = dict(
            {
                "company_name": "FastFix Ltd",
                "contact_person": "Jane Doe",
                "service_type": "tire_replacement",
                "hourly_rate": 85.0,
            }
        )
        bad_data["company_name"] = "X" * 300
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(bad_data)

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = FleetSubcontractorManagementManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = FleetSubcontractorManagementManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = FleetSubcontractorManagementManager(tmp_storage, default_config)
        mgr.create(
            {
                "company_name": "FastFix Ltd",
                "contact_person": "Jane Doe",
                "service_type": "tire_replacement",
                "hourly_rate": 85.0,
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_update_rating_not_found(self, tmp_storage, default_config):
        mgr = FleetSubcontractorManagementManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.update_rating("fake-id", 4.5)
