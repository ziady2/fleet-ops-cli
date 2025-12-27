import pytest

from fleet_ops.dispatch_operations import DispatchOperationsManager
from fleet_ops.exceptions import (
    AuthenticationError,
    NotFoundError,
    ValidationError,
)


class TestDispatchOperations:
    def test_create(self, tmp_storage, default_config):
        mgr = DispatchOperationsManager(tmp_storage, default_config)
        o = mgr.create(
            {
                "order_number": "ORD-001",
                "vehicle_id": "v-001",
                "driver_id": "d-001",
                "destination": "Chicago",
            }
        )
        assert o["order_number"] == "ORD-001"
        assert "id" in o
        assert "created_at" in o

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = DispatchOperationsManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"order_number": "X"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = DispatchOperationsManager(tmp_storage, default_config)
        o = mgr.create(
            {
                "order_number": "ORD-001",
                "vehicle_id": "v-001",
                "driver_id": "d-001",
                "destination": "Chicago",
            }
        )
        with pytest.raises(ValueError, match="protected"):
            mgr.update(o["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = DispatchOperationsManager(tmp_storage, default_config)
        o = mgr.create(
            {
                "order_number": "ORD-001",
                "vehicle_id": "v-001",
                "driver_id": "d-001",
                "destination": "Chicago",
            }
        )
        with pytest.raises(ValueError, match="Unknown"):
            mgr.update(o["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = DispatchOperationsManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(
                {
                    "order_number": "X" * 150,
                    "vehicle_id": "v-001",
                    "driver_id": "d-001",
                    "destination": "Chicago",
                }
            )

    def test_mark_delivered(self, tmp_storage, default_config):
        mgr = DispatchOperationsManager(tmp_storage, default_config)
        o = mgr.create(
            {
                "order_number": "ORD-001",
                "vehicle_id": "v-001",
                "driver_id": "d-001",
                "destination": "Chicago",
            }
        )
        result = mgr.mark_delivered(o["id"], "Delivered successfully")
        assert result["delivered_at"] is not None

    def test_mark_delivered_not_found(self, tmp_storage, default_config):
        mgr = DispatchOperationsManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.mark_delivered("fake-id", "notes")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = DispatchOperationsManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = DispatchOperationsManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = DispatchOperationsManager(tmp_storage, default_config)
        mgr.create(
            {
                "order_number": "ORD-001",
                "vehicle_id": "v-001",
                "driver_id": "d-001",
                "destination": "Chicago",
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_get(self, tmp_storage, default_config):
        mgr = DispatchOperationsManager(tmp_storage, default_config)
        o = mgr.create(
            {
                "order_number": "ORD-001",
                "vehicle_id": "v-001",
                "driver_id": "d-001",
                "destination": "Chicago",
            }
        )
        found = mgr.get(o["id"])
        assert found is not None
        assert found["id"] == o["id"]

    def test_get_not_found(self, tmp_storage, default_config):
        mgr = DispatchOperationsManager(tmp_storage, default_config)
        assert mgr.get("nonexistent") is None

    def test_delete(self, tmp_storage, default_config):
        mgr = DispatchOperationsManager(tmp_storage, default_config)
        o = mgr.create(
            {
                "order_number": "ORD-001",
                "vehicle_id": "v-001",
                "driver_id": "d-001",
                "destination": "Chicago",
            }
        )
        assert mgr.delete(o["id"]) is True
        assert mgr.get(o["id"]) is None

    def test_access_denied(self, tmp_storage):
        mgr = DispatchOperationsManager(tmp_storage, {})
        with pytest.raises(AuthenticationError):
            mgr.list_items()

    def test_list_items(self, tmp_storage, default_config):
        mgr = DispatchOperationsManager(tmp_storage, default_config)
        mgr.create(
            {
                "order_number": "ORD-001",
                "vehicle_id": "v-001",
                "driver_id": "d-001",
                "destination": "Chicago",
            }
        )
        items = mgr.list_items()
        assert len(items) == 1
