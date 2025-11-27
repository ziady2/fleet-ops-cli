"""Tests for supply_chain_visibility module."""

import pytest

from fleet_ops.supply_chain_visibility import SupplyChainVisibilityManager
from fleet_ops.exceptions import NotFoundError, ValidationError


class TestSupplyChainVisibilityManager:
    def test_create(self, tmp_storage, default_config):
        mgr = SupplyChainVisibilityManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "order_id": "ord-01",
                "origin": "NYC",
                "destination": "LA",
            }
        )
        assert "id" in item
        assert "created_at" in item

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = SupplyChainVisibilityManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = SupplyChainVisibilityManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "order_id": "ord-01",
                "origin": "NYC",
                "destination": "LA",
            }
        )
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = SupplyChainVisibilityManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "order_id": "ord-01",
                "origin": "NYC",
                "destination": "LA",
            }
        )
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = SupplyChainVisibilityManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(
                {
                    "order_id": "X" * 200,
                    "origin": "NYC",
                    "destination": "LA",
                }
            )

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = SupplyChainVisibilityManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_pagination(self, tmp_storage, default_config):
        mgr = SupplyChainVisibilityManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = SupplyChainVisibilityManager(tmp_storage, default_config)
        mgr.create(
            {
                "order_id": "ord-01",
                "origin": "NYC",
                "destination": "LA",
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_update_checkpoint_not_found(self, tmp_storage, default_config):
        mgr = SupplyChainVisibilityManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.update_checkpoint("fake-id", 1)
