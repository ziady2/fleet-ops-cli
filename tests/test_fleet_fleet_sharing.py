"""Tests for fleet_fleet_sharing."""

import pytest

from fleet_ops.exceptions import NotFoundError, ValidationError
from fleet_ops.fleet_fleet_sharing import FleetFleetSharingManager


class TestFleetFleetSharing:
    def test_create(self, tmp_storage, default_config):
        mgr = FleetFleetSharingManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "agreement_id": "AGR-001",
                "partner_company": "Partner Logistics",
                "vehicle_count": 5,
            }
        )
        assert item["agreement_id"] == "AGR-001"
        assert "id" in item
        assert "created_at" in item

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = FleetFleetSharingManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"agreement_id": "AGR-001"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = FleetFleetSharingManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "agreement_id": "AGR-001",
                "partner_company": "Partner Logistics",
                "vehicle_count": 5,
            }
        )
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = FleetFleetSharingManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "agreement_id": "AGR-001",
                "partner_company": "Partner Logistics",
                "vehicle_count": 5,
            }
        )
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = FleetFleetSharingManager(tmp_storage, default_config)
        bad_data = {
            "agreement_id": "AGR-001",
            "partner_company": "Partner Logistics",
            "vehicle_count": 5,
        }
        bad_data["agreement_id"] = "X" * 500
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(bad_data)

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = FleetFleetSharingManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = FleetFleetSharingManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = FleetFleetSharingManager(tmp_storage, default_config)
        mgr.create(
            {
                "agreement_id": "AGR-001",
                "partner_company": "Partner Logistics",
                "vehicle_count": 5,
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_activate_agreement_not_found(self, tmp_storage, default_config):
        mgr = FleetFleetSharingManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.activate_agreement("fake-id")
