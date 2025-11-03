"""Tests for fleet_mobile_workshop."""

import pytest

from fleet_ops.exceptions import NotFoundError, ValidationError
from fleet_ops.fleet_mobile_workshop import FleetMobileWorkshopManager


class TestFleetMobileWorkshop:
    def test_create(self, tmp_storage, default_config):
        mgr = FleetMobileWorkshopManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "workshop_id": "MW-001",
                "technician_id": "TECH-001",
                "service_type": "brake_repair",
            }
        )
        assert item["workshop_id"] == "MW-001"
        assert "id" in item
        assert "created_at" in item

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = FleetMobileWorkshopManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"workshop_id": "MW-001"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = FleetMobileWorkshopManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "workshop_id": "MW-001",
                "technician_id": "TECH-001",
                "service_type": "brake_repair",
            }
        )
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = FleetMobileWorkshopManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "workshop_id": "MW-001",
                "technician_id": "TECH-001",
                "service_type": "brake_repair",
            }
        )
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = FleetMobileWorkshopManager(tmp_storage, default_config)
        bad_data = {
            "workshop_id": "MW-001",
            "technician_id": "TECH-001",
            "service_type": "brake_repair",
        }
        bad_data["workshop_id"] = "X" * 500
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(bad_data)

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = FleetMobileWorkshopManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = FleetMobileWorkshopManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = FleetMobileWorkshopManager(tmp_storage, default_config)
        mgr.create(
            {
                "workshop_id": "MW-001",
                "technician_id": "TECH-001",
                "service_type": "brake_repair",
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_complete_job_not_found(self, tmp_storage, default_config):
        mgr = FleetMobileWorkshopManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.complete_job("fake-id", 250.0)
