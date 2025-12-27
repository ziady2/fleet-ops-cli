import pytest

from fleet_ops.exceptions import (
    AuthenticationError,
    NotFoundError,
    ValidationError,
)
from fleet_ops.tire_management import TireManagementManager


class TestTireManagement:
    def test_create(self, tmp_storage, default_config):
        mgr = TireManagementManager(tmp_storage, default_config)
        t = mgr.create(
            {
                "serial_number": "TR-00001",
                "brand": "Michelin",
                "size": "295/80R22.5",
                "vehicle_id": "v-001",
            }
        )
        assert t["serial_number"] == "TR-00001"
        assert "id" in t
        assert "created_at" in t

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = TireManagementManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"serial_number": "X"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = TireManagementManager(tmp_storage, default_config)
        t = mgr.create(
            {
                "serial_number": "TR-00001",
                "brand": "Michelin",
                "size": "295/80R22.5",
                "vehicle_id": "v-001",
            }
        )
        with pytest.raises(ValueError, match="protected"):
            mgr.update(t["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = TireManagementManager(tmp_storage, default_config)
        t = mgr.create(
            {
                "serial_number": "TR-00001",
                "brand": "Michelin",
                "size": "295/80R22.5",
                "vehicle_id": "v-001",
            }
        )
        with pytest.raises(ValueError, match="Unknown"):
            mgr.update(t["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = TireManagementManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(
                {
                    "serial_number": "X" * 150,
                    "brand": "Michelin",
                    "size": "295/80R22.5",
                    "vehicle_id": "v-001",
                }
            )

    def test_update_tread_depth(self, tmp_storage, default_config):
        mgr = TireManagementManager(tmp_storage, default_config)
        t = mgr.create(
            {
                "serial_number": "TR-00001",
                "brand": "Michelin",
                "size": "295/80R22.5",
                "vehicle_id": "v-001",
            }
        )
        result = mgr.update_tread_depth(t["id"], 5.0)
        assert result["tread_depth_mm"] == 5.0

    def test_update_tread_depth_not_found(self, tmp_storage, default_config):
        mgr = TireManagementManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.update_tread_depth("fake-id", 5.0)

    def test_update_tread_depth_validation(self, tmp_storage, default_config):
        mgr = TireManagementManager(tmp_storage, default_config)
        t = mgr.create(
            {
                "serial_number": "TR-00001",
                "brand": "Michelin",
                "size": "295/80R22.5",
                "vehicle_id": "v-001",
            }
        )
        with pytest.raises(ValidationError, match="negative"):
            mgr.update_tread_depth(t["id"], -1.0)

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = TireManagementManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = TireManagementManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = TireManagementManager(tmp_storage, default_config)
        mgr.create(
            {
                "serial_number": "TR-00001",
                "brand": "Michelin",
                "size": "295/80R22.5",
                "vehicle_id": "v-001",
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_get(self, tmp_storage, default_config):
        mgr = TireManagementManager(tmp_storage, default_config)
        t = mgr.create(
            {
                "serial_number": "TR-00001",
                "brand": "Michelin",
                "size": "295/80R22.5",
                "vehicle_id": "v-001",
            }
        )
        found = mgr.get(t["id"])
        assert found is not None
        assert found["id"] == t["id"]

    def test_get_not_found(self, tmp_storage, default_config):
        mgr = TireManagementManager(tmp_storage, default_config)
        assert mgr.get("nonexistent") is None

    def test_delete(self, tmp_storage, default_config):
        mgr = TireManagementManager(tmp_storage, default_config)
        t = mgr.create(
            {
                "serial_number": "TR-00001",
                "brand": "Michelin",
                "size": "295/80R22.5",
                "vehicle_id": "v-001",
            }
        )
        assert mgr.delete(t["id"]) is True
        assert mgr.get(t["id"]) is None

    def test_access_denied(self, tmp_storage):
        mgr = TireManagementManager(tmp_storage, {})
        with pytest.raises(AuthenticationError):
            mgr.list_items()

    def test_list_items(self, tmp_storage, default_config):
        mgr = TireManagementManager(tmp_storage, default_config)
        mgr.create(
            {
                "serial_number": "TR-00001",
                "brand": "Michelin",
                "size": "295/80R22.5",
                "vehicle_id": "v-001",
            }
        )
        items = mgr.list_items()
        assert len(items) == 1
