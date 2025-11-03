"""Tests for fleet_branding_management."""

import pytest

from fleet_ops.exceptions import NotFoundError, ValidationError
from fleet_ops.fleet_branding_management import FleetBrandingManagementManager


class TestFleetBrandingManagement:
    def test_create(self, tmp_storage, default_config):
        mgr = FleetBrandingManagementManager(tmp_storage, default_config)
        result = mgr.create(
            {
                "vehicle_id": "VH-001",
                "branding_type": "full_wrap",
                "design_name": "Company Logo v2",
                "applied_date": "2024-01-15",
            }
        )
        assert result["vehicle_id"] == "VH-001"
        assert "id" in result
        assert "created_at" in result

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = FleetBrandingManagementManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"vehicle_id": "X"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = FleetBrandingManagementManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "vehicle_id": "VH-001",
                "branding_type": "full_wrap",
                "design_name": "Company Logo v2",
                "applied_date": "2024-01-15",
            }
        )
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = FleetBrandingManagementManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "vehicle_id": "VH-001",
                "branding_type": "full_wrap",
                "design_name": "Company Logo v2",
                "applied_date": "2024-01-15",
            }
        )
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = FleetBrandingManagementManager(tmp_storage, default_config)
        bad_data = dict(
            {
                "vehicle_id": "VH-001",
                "branding_type": "full_wrap",
                "design_name": "Company Logo v2",
                "applied_date": "2024-01-15",
            }
        )
        bad_data["vehicle_id"] = "X" * 150
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(bad_data)

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = FleetBrandingManagementManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = FleetBrandingManagementManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = FleetBrandingManagementManager(tmp_storage, default_config)
        mgr.create(
            {
                "vehicle_id": "VH-001",
                "branding_type": "full_wrap",
                "design_name": "Company Logo v2",
                "applied_date": "2024-01-15",
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_schedule_removal_not_found(self, tmp_storage, default_config):
        mgr = FleetBrandingManagementManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.schedule_removal("fake-id", "2024-12-31")
