import pytest

from fleet_ops.exceptions import ValidationError
from fleet_ops.warranty_management import WarrantyManagementManager


class TestWarrantyManagement:
    def test_create(self, tmp_storage, default_config):
        mgr = WarrantyManagementManager(tmp_storage, default_config)
        result = mgr.create(
            {
                "end_date": "2025-01-15",
                "provider": "test_provider",
                "start_date": "2025-01-15",
                "vehicle_id": "test_vehicle_id",
                "warranty_type": "test_warranty_type",
            }
        )
        assert "id" in result
        assert "created_at" in result

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = WarrantyManagementManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"name": "x"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = WarrantyManagementManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "end_date": "2025-01-15",
                "provider": "test_provider",
                "start_date": "2025-01-15",
                "vehicle_id": "test_vehicle_id",
                "warranty_type": "test_warranty_type",
            }
        )
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = WarrantyManagementManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "end_date": "2025-01-15",
                "provider": "test_provider",
                "start_date": "2025-01-15",
                "vehicle_id": "test_vehicle_id",
                "warranty_type": "test_warranty_type",
            }
        )
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = WarrantyManagementManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(
                {
                    "end_date": "2025-01-15",
                    "provider": "test_provider",
                    "start_date": "2025-01-15",
                    "vehicle_id": "XXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX",
                    "warranty_type": "test_warranty_type",
                }
            )

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = WarrantyManagementManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_list_items(self, tmp_storage, default_config):
        mgr = WarrantyManagementManager(tmp_storage, default_config)
        mgr.create(
            {
                "end_date": "2025-01-15",
                "provider": "test_provider",
                "start_date": "2025-01-15",
                "vehicle_id": "test_vehicle_id",
                "warranty_type": "test_warranty_type",
            }
        )
        result = mgr.list_items()
        assert len(result) == 1

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = WarrantyManagementManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = WarrantyManagementManager(tmp_storage, default_config)
        mgr.create(
            {
                "end_date": "2025-01-15",
                "provider": "test_provider",
                "start_date": "2025-01-15",
                "vehicle_id": "test_vehicle_id",
                "warranty_type": "test_warranty_type",
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_get(self, tmp_storage, default_config):
        mgr = WarrantyManagementManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "end_date": "2025-01-15",
                "provider": "test_provider",
                "start_date": "2025-01-15",
                "vehicle_id": "test_vehicle_id",
                "warranty_type": "test_warranty_type",
            }
        )
        found = mgr.get(item["id"])
        assert found["id"] == item["id"]

    def test_get_not_found(self, tmp_storage, default_config):
        mgr = WarrantyManagementManager(tmp_storage, default_config)
        assert mgr.get("nonexistent") is None

    def test_access_denied(self, tmp_storage):
        mgr = WarrantyManagementManager(tmp_storage, {})
        from fleet_ops.exceptions import AuthenticationError

        with pytest.raises(AuthenticationError):
            mgr.list_unbound()
