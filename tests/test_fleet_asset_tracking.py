"""Tests for fleet asset tracking manager."""

import pytest

from fleet_ops.exceptions import NotFoundError, ValidationError
from fleet_ops.fleet_asset_tracking import FleetAssetTrackingManager


class TestFleetAssetTracking:
    def test_create_asset(self, tmp_storage, default_config):
        mgr = FleetAssetTrackingManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "asset_id": "AST-001",
                "asset_type": "trailer",
                "tracking_device_id": "DEV-001",
            }
        )
        assert item["asset_id"] == "AST-001"
        assert "id" in item

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = FleetAssetTrackingManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"asset_id": "X"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = FleetAssetTrackingManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "asset_id": "A1",
                "asset_type": "trailer",
                "tracking_device_id": "D1",
            }
        )
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = FleetAssetTrackingManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "asset_id": "A1",
                "asset_type": "trailer",
                "tracking_device_id": "D1",
            }
        )
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = FleetAssetTrackingManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(
                {
                    "asset_id": "X" * 200,
                    "asset_type": "trailer",
                    "tracking_device_id": "D1",
                }
            )

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = FleetAssetTrackingManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = FleetAssetTrackingManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = FleetAssetTrackingManager(tmp_storage, default_config)
        mgr.create(
            {
                "asset_id": "A1",
                "asset_type": "trailer",
                "tracking_device_id": "D1",
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_update_condition_not_found(self, tmp_storage, default_config):
        mgr = FleetAssetTrackingManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.update_condition("fake-id", "good")
