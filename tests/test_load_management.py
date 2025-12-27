import pytest

from fleet_ops.exceptions import (
    AuthenticationError,
    NotFoundError,
    ValidationError,
)
from fleet_ops.load_management import LoadManagementManager


class TestLoadManagement:
    def test_create(self, tmp_storage, default_config):
        mgr = LoadManagementManager(tmp_storage, default_config)
        load_item = mgr.create(
            {
                "load_number": "LD-001",
                "vehicle_id": "v-001",
                "weight_kg": 5000,
                "cargo_type": "general",
            }
        )
        assert load_item["load_number"] == "LD-001"
        assert "id" in load_item
        assert "created_at" in load_item

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = LoadManagementManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"load_number": "X"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = LoadManagementManager(tmp_storage, default_config)
        load_item = mgr.create(
            {
                "load_number": "LD-001",
                "vehicle_id": "v-001",
                "weight_kg": 5000,
                "cargo_type": "general",
            }
        )
        with pytest.raises(ValueError, match="protected"):
            mgr.update(load_item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = LoadManagementManager(tmp_storage, default_config)
        load_item = mgr.create(
            {
                "load_number": "LD-001",
                "vehicle_id": "v-001",
                "weight_kg": 5000,
                "cargo_type": "general",
            }
        )
        with pytest.raises(ValueError, match="Unknown"):
            mgr.update(load_item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = LoadManagementManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(
                {
                    "load_number": "X" * 150,
                    "vehicle_id": "v-001",
                    "weight_kg": 5000,
                    "cargo_type": "general",
                }
            )

    def test_assign_vehicle(self, tmp_storage, default_config):
        mgr = LoadManagementManager(tmp_storage, default_config)
        load_item = mgr.create(
            {
                "load_number": "LD-001",
                "vehicle_id": "v-001",
                "weight_kg": 5000,
                "cargo_type": "general",
            }
        )
        result = mgr.assign_vehicle(load_item["id"], "v-002")
        assert result["vehicle_id"] == "v-002"

    def test_assign_vehicle_not_found(self, tmp_storage, default_config):
        mgr = LoadManagementManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.assign_vehicle("fake-id", "v-002")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = LoadManagementManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = LoadManagementManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = LoadManagementManager(tmp_storage, default_config)
        mgr.create(
            {
                "load_number": "LD-001",
                "vehicle_id": "v-001",
                "weight_kg": 5000,
                "cargo_type": "general",
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_get(self, tmp_storage, default_config):
        mgr = LoadManagementManager(tmp_storage, default_config)
        load_item = mgr.create(
            {
                "load_number": "LD-001",
                "vehicle_id": "v-001",
                "weight_kg": 5000,
                "cargo_type": "general",
            }
        )
        found = mgr.get(load_item["id"])
        assert found is not None
        assert found["id"] == load_item["id"]

    def test_get_not_found(self, tmp_storage, default_config):
        mgr = LoadManagementManager(tmp_storage, default_config)
        assert mgr.get("nonexistent") is None

    def test_delete(self, tmp_storage, default_config):
        mgr = LoadManagementManager(tmp_storage, default_config)
        load_item = mgr.create(
            {
                "load_number": "LD-001",
                "vehicle_id": "v-001",
                "weight_kg": 5000,
                "cargo_type": "general",
            }
        )
        assert mgr.delete(load_item["id"]) is True
        assert mgr.get(load_item["id"]) is None

    def test_access_denied(self, tmp_storage):
        mgr = LoadManagementManager(tmp_storage, {})
        with pytest.raises(AuthenticationError):
            mgr.list_items()

    def test_list_items(self, tmp_storage, default_config):
        mgr = LoadManagementManager(tmp_storage, default_config)
        mgr.create(
            {
                "load_number": "LD-001",
                "vehicle_id": "v-001",
                "weight_kg": 5000,
                "cargo_type": "general",
            }
        )
        items = mgr.list_items()
        assert len(items) == 1
