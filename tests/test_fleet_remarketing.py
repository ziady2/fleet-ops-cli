"""Tests for fleet_remarketing."""

import pytest

from fleet_ops.fleet_remarketing import FleetRemarketingManager
from fleet_ops.exceptions import NotFoundError, ValidationError


class TestFleetRemarketing:
    def test_create(self, tmp_storage, default_config):
        mgr = FleetRemarketingManager(tmp_storage, default_config)
        result = mgr.create(
            {"asset_id": "AST-001", "channel": "auction", "listing_price": 25000.0, "condition": "good"}
        )
        assert result["asset_id"] == "AST-001"
        assert "id" in result
        assert "created_at" in result

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = FleetRemarketingManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"asset_id": "X"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = FleetRemarketingManager(tmp_storage, default_config)
        item = mgr.create({"asset_id": "AST-001", "channel": "auction", "listing_price": 25000.0, "condition": "good"})
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = FleetRemarketingManager(tmp_storage, default_config)
        item = mgr.create({"asset_id": "AST-001", "channel": "auction", "listing_price": 25000.0, "condition": "good"})
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = FleetRemarketingManager(tmp_storage, default_config)
        bad_data = dict({"asset_id": "AST-001", "channel": "auction", "listing_price": 25000.0, "condition": "good"})
        bad_data["asset_id"] = "X" * 150
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(bad_data)

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = FleetRemarketingManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = FleetRemarketingManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = FleetRemarketingManager(tmp_storage, default_config)
        mgr.create({"asset_id": "AST-001", "channel": "auction", "listing_price": 25000.0, "condition": "good"})
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_finalize_sale_not_found(self, tmp_storage, default_config):
        mgr = FleetRemarketingManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.finalize_sale("fake-id", "John Doe", 20000.0)
