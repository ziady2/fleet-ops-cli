"""Tests for AssetLifecycleManager."""

import pytest

from fleet_ops.asset_lifecycle import AssetLifecycleManager
from fleet_ops.exceptions import NotFoundError, ValidationError


class TestAssetLifecycleManager:
    def test_create(self, tmp_storage, default_config):
        mgr = AssetLifecycleManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "acquisition_cost": 50000,
                "acquisition_date": "2023-01-15",
                "asset_id": "test-asset_id",
                "asset_type": "test-asset_type",
            }
        )
        assert "id" in item
        assert "created_at" in item

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = AssetLifecycleManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"acquisition_cost": "x"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = AssetLifecycleManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "acquisition_cost": 50000,
                "acquisition_date": "2023-01-15",
                "asset_id": "test-asset_id",
                "asset_type": "test-asset_type",
            }
        )
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = AssetLifecycleManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "acquisition_cost": 50000,
                "acquisition_date": "2023-01-15",
                "asset_id": "test-asset_id",
                "asset_type": "test-asset_type",
            }
        )
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = AssetLifecycleManager(tmp_storage, default_config)
        data = {
            "acquisition_cost": 50000,
            "acquisition_date": "2023-01-15",
            "asset_id": "test-asset_id",
            "asset_type": "test-asset_type",
        }
        data["asset_id"] = "X" * 60
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(data)

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = AssetLifecycleManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = AssetLifecycleManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = AssetLifecycleManager(tmp_storage, default_config)
        mgr.create(
            {
                "acquisition_cost": 50000,
                "acquisition_date": "2023-01-15",
                "asset_id": "test-asset_id",
                "asset_type": "test-asset_type",
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) >= 1
        assert audits[0]["action"] == "create"

    def test_access_denied(self, tmp_storage):
        mgr = AssetLifecycleManager(tmp_storage, {})
        from fleet_ops.exceptions import AuthenticationError

        with pytest.raises(AuthenticationError):
            mgr.create(
                {
                    "acquisition_cost": 50000,
                    "acquisition_date": "2023-01-15",
                    "asset_id": "test-asset_id",
                    "asset_type": "test-asset_type",
                }
            )

    def test_calculate_depreciation(self, tmp_storage, default_config):
        mgr = AssetLifecycleManager(tmp_storage, default_config)
        mgr.create(
            {
                "acquisition_cost": 50000,
                "acquisition_date": "2023-01-15",
                "asset_id": "test-asset_id",
                "asset_type": "test-asset_type",
            }
        )
        item = mgr.create(
            {
                "acquisition_cost": 50000,
                "acquisition_date": "2023-01-15",
                "asset_id": "test-asset_id",
                "asset_type": "test-asset_type",
            }
        )
        result = mgr.calculate_depreciation(item["id"])
        assert result is not None

    def test_dispose_asset_not_found(self, tmp_storage, default_config):
        mgr = AssetLifecycleManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.dispose_asset("fake-id", "sale", 10000.0)
