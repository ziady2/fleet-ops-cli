"""Tests for fleet_last_mile."""

import pytest

from fleet_ops.fleet_last_mile import FleetLastMileManager
from fleet_ops.exceptions import NotFoundError, ValidationError


class TestFleetLastMile:
    def test_create(self, tmp_storage, default_config):
        mgr = FleetLastMileManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "delivery_id": "DL-001",
                "customer_address": "123 Main St",
                "delivery_zone": "zone-A",
            }
        )
        assert item["delivery_id"] == "DL-001"
        assert "id" in item
        assert "created_at" in item

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = FleetLastMileManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"delivery_id": "DL-001"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = FleetLastMileManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "delivery_id": "DL-001",
                "customer_address": "123 Main St",
                "delivery_zone": "zone-A",
            }
        )
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = FleetLastMileManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "delivery_id": "DL-001",
                "customer_address": "123 Main St",
                "delivery_zone": "zone-A",
            }
        )
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = FleetLastMileManager(tmp_storage, default_config)
        bad_data = {
            "delivery_id": "DL-001",
            "customer_address": "123 Main St",
            "delivery_zone": "zone-A",
        }
        bad_data["delivery_id"] = "X" * 500
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(bad_data)

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = FleetLastMileManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = FleetLastMileManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = FleetLastMileManager(tmp_storage, default_config)
        mgr.create(
            {
                "delivery_id": "DL-001",
                "customer_address": "123 Main St",
                "delivery_zone": "zone-A",
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_mark_delivered_not_found(self, tmp_storage, default_config):
        mgr = FleetLastMileManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.mark_delivered("fake-id", "photo-proof")
