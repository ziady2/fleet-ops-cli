"""Tests for fleet_yard_management."""

import pytest

from fleet_ops.fleet_yard_management import FleetYardManagementManager
from fleet_ops.exceptions import NotFoundError, ValidationError


class TestFleetYardManagement:
    def test_create(self, tmp_storage, default_config):
        mgr = FleetYardManagementManager(tmp_storage, default_config)
        result = mgr.create(
            {"yard_name": "Main Depot", "location": "123 Industrial Rd", "total_spots": 100, "yard_type": "parking"}
        )
        assert result["yard_name"] == "Main Depot"
        assert "id" in result
        assert "created_at" in result

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = FleetYardManagementManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"yard_name": "X"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = FleetYardManagementManager(tmp_storage, default_config)
        item = mgr.create(
            {"yard_name": "Main Depot", "location": "123 Industrial Rd", "total_spots": 100, "yard_type": "parking"}
        )
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = FleetYardManagementManager(tmp_storage, default_config)
        item = mgr.create(
            {"yard_name": "Main Depot", "location": "123 Industrial Rd", "total_spots": 100, "yard_type": "parking"}
        )
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = FleetYardManagementManager(tmp_storage, default_config)
        bad_data = dict(
            {"yard_name": "Main Depot", "location": "123 Industrial Rd", "total_spots": 100, "yard_type": "parking"}
        )
        bad_data["yard_name"] = "X" * 300
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(bad_data)

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = FleetYardManagementManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = FleetYardManagementManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = FleetYardManagementManager(tmp_storage, default_config)
        mgr.create(
            {"yard_name": "Main Depot", "location": "123 Industrial Rd", "total_spots": 100, "yard_type": "parking"}
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_update_occupancy_not_found(self, tmp_storage, default_config):
        mgr = FleetYardManagementManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.update_occupancy("fake-id", 50)
