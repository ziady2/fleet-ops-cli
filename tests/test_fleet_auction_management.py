"""Tests for fleet auction management."""

import pytest

from fleet_ops.exceptions import NotFoundError, ValidationError
from fleet_ops.fleet_auction_management import FleetAuctionManagementManager


class TestFleetAuctionManagement:
    def test_create(self, tmp_storage, default_config):
        mgr = FleetAuctionManagementManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "vehicle_id": "V-001",
                "auction_house": "Barrett-Jackson",
                "listing_date": "2024-06-15",
            }
        )
        assert item["auction_house"] == "Barrett-Jackson"
        assert "id" in item

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = FleetAuctionManagementManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"vehicle_id": "V-001"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = FleetAuctionManagementManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "vehicle_id": "V-001",
                "auction_house": "Barrett-Jackson",
                "listing_date": "2024-06-15",
            }
        )
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = FleetAuctionManagementManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "vehicle_id": "V-001",
                "auction_house": "Barrett-Jackson",
                "listing_date": "2024-06-15",
            }
        )
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = FleetAuctionManagementManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(
                {
                    "vehicle_id": "V" * 200,
                    "auction_house": "Barrett-Jackson",
                    "listing_date": "2024-06-15",
                }
            )

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = FleetAuctionManagementManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = FleetAuctionManagementManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = FleetAuctionManagementManager(tmp_storage, default_config)
        mgr.create(
            {
                "vehicle_id": "V-001",
                "auction_house": "Barrett-Jackson",
                "listing_date": "2024-06-15",
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_record_sale_not_found(self, tmp_storage, default_config):
        mgr = FleetAuctionManagementManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.record_sale("fake-id", 25000.0, "buyer-1")
