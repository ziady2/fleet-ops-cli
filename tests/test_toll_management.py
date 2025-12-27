import pytest

from fleet_ops.exceptions import (
    AuthenticationError,
    NotFoundError,
    ValidationError,
)
from fleet_ops.toll_management import TollManagementManager


class TestTollManagement:
    def test_create(self, tmp_storage, default_config):
        mgr = TollManagementManager(tmp_storage, default_config)
        t = mgr.create(
            {
                "vehicle_id": "v-001",
                "toll_plaza": "GW Bridge",
                "amount": 15.5,
                "date": "2025-05-01",
            }
        )
        assert t["vehicle_id"] == "v-001"
        assert "id" in t
        assert "created_at" in t

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = TollManagementManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"vehicle_id": "X"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = TollManagementManager(tmp_storage, default_config)
        t = mgr.create(
            {
                "vehicle_id": "v-001",
                "toll_plaza": "GW Bridge",
                "amount": 15.5,
                "date": "2025-05-01",
            }
        )
        with pytest.raises(ValueError, match="protected"):
            mgr.update(t["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = TollManagementManager(tmp_storage, default_config)
        t = mgr.create(
            {
                "vehicle_id": "v-001",
                "toll_plaza": "GW Bridge",
                "amount": 15.5,
                "date": "2025-05-01",
            }
        )
        with pytest.raises(ValueError, match="Unknown"):
            mgr.update(t["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = TollManagementManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(
                {
                    "vehicle_id": "v-001",
                    "toll_plaza": "X" * 250,
                    "amount": 15.5,
                    "date": "2025-05-01",
                }
            )

    def test_add_transponder(self, tmp_storage, default_config):
        mgr = TollManagementManager(tmp_storage, default_config)
        t = mgr.create(
            {
                "vehicle_id": "v-001",
                "toll_plaza": "GW Bridge",
                "amount": 15.5,
                "date": "2025-05-01",
            }
        )
        result = mgr.add_transponder(t["id"], "EZP-001")
        assert result["transponder_id"] == "EZP-001"

    def test_add_transponder_not_found(self, tmp_storage, default_config):
        mgr = TollManagementManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.add_transponder("fake-id", "EZP-001")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = TollManagementManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = TollManagementManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = TollManagementManager(tmp_storage, default_config)
        mgr.create(
            {
                "vehicle_id": "v-001",
                "toll_plaza": "GW Bridge",
                "amount": 15.5,
                "date": "2025-05-01",
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_get(self, tmp_storage, default_config):
        mgr = TollManagementManager(tmp_storage, default_config)
        t = mgr.create(
            {
                "vehicle_id": "v-001",
                "toll_plaza": "GW Bridge",
                "amount": 15.5,
                "date": "2025-05-01",
            }
        )
        found = mgr.get(t["id"])
        assert found is not None
        assert found["id"] == t["id"]

    def test_get_not_found(self, tmp_storage, default_config):
        mgr = TollManagementManager(tmp_storage, default_config)
        assert mgr.get("nonexistent") is None

    def test_delete(self, tmp_storage, default_config):
        mgr = TollManagementManager(tmp_storage, default_config)
        t = mgr.create(
            {
                "vehicle_id": "v-001",
                "toll_plaza": "GW Bridge",
                "amount": 15.5,
                "date": "2025-05-01",
            }
        )
        assert mgr.delete(t["id"]) is True
        assert mgr.get(t["id"]) is None

    def test_access_denied(self, tmp_storage):
        mgr = TollManagementManager(tmp_storage, {})
        with pytest.raises(AuthenticationError):
            mgr.list_items()

    def test_list_items(self, tmp_storage, default_config):
        mgr = TollManagementManager(tmp_storage, default_config)
        mgr.create(
            {
                "vehicle_id": "v-001",
                "toll_plaza": "GW Bridge",
                "amount": 15.5,
                "date": "2025-05-01",
            }
        )
        items = mgr.list_items()
        assert len(items) == 1
