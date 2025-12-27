import pytest

from fleet_ops.exceptions import (
    AuthenticationError,
    NotFoundError,
    ValidationError,
)
from fleet_ops.maintenance_scheduling import MaintenanceSchedulingManager


class TestMaintenanceScheduling:
    def test_create(self, tmp_storage, default_config):
        mgr = MaintenanceSchedulingManager(tmp_storage, default_config)
        s = mgr.create(
            {
                "vehicle_id": "v-001",
                "maintenance_type": "oil_change",
                "scheduled_date": "2025-06-01",
                "priority": "high",
            }
        )
        assert s["vehicle_id"] == "v-001"
        assert "id" in s
        assert "created_at" in s

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = MaintenanceSchedulingManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"vehicle_id": "X"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = MaintenanceSchedulingManager(tmp_storage, default_config)
        s = mgr.create(
            {
                "vehicle_id": "v-001",
                "maintenance_type": "oil_change",
                "scheduled_date": "2025-06-01",
                "priority": "high",
            }
        )
        with pytest.raises(ValueError, match="protected"):
            mgr.update(s["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = MaintenanceSchedulingManager(tmp_storage, default_config)
        s = mgr.create(
            {
                "vehicle_id": "v-001",
                "maintenance_type": "oil_change",
                "scheduled_date": "2025-06-01",
                "priority": "high",
            }
        )
        with pytest.raises(ValueError, match="Unknown"):
            mgr.update(s["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = MaintenanceSchedulingManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(
                {
                    "vehicle_id": "v-001",
                    "maintenance_type": "X" * 150,
                    "scheduled_date": "2025-06-01",
                    "priority": "high",
                }
            )

    def test_complete_maintenance(self, tmp_storage, default_config):
        mgr = MaintenanceSchedulingManager(tmp_storage, default_config)
        s = mgr.create(
            {
                "vehicle_id": "v-001",
                "maintenance_type": "oil_change",
                "scheduled_date": "2025-06-01",
                "priority": "high",
            }
        )
        result = mgr.complete_maintenance(s["id"], "Done")
        assert result["completed_date"] is not None

    def test_complete_maintenance_not_found(self, tmp_storage, default_config):
        mgr = MaintenanceSchedulingManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.complete_maintenance("fake-id", "Done")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = MaintenanceSchedulingManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = MaintenanceSchedulingManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = MaintenanceSchedulingManager(tmp_storage, default_config)
        mgr.create(
            {
                "vehicle_id": "v-001",
                "maintenance_type": "oil_change",
                "scheduled_date": "2025-06-01",
                "priority": "high",
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_get(self, tmp_storage, default_config):
        mgr = MaintenanceSchedulingManager(tmp_storage, default_config)
        s = mgr.create(
            {
                "vehicle_id": "v-001",
                "maintenance_type": "oil_change",
                "scheduled_date": "2025-06-01",
                "priority": "high",
            }
        )
        found = mgr.get(s["id"])
        assert found is not None
        assert found["id"] == s["id"]

    def test_get_not_found(self, tmp_storage, default_config):
        mgr = MaintenanceSchedulingManager(tmp_storage, default_config)
        assert mgr.get("nonexistent") is None

    def test_delete(self, tmp_storage, default_config):
        mgr = MaintenanceSchedulingManager(tmp_storage, default_config)
        s = mgr.create(
            {
                "vehicle_id": "v-001",
                "maintenance_type": "oil_change",
                "scheduled_date": "2025-06-01",
                "priority": "high",
            }
        )
        assert mgr.delete(s["id"]) is True
        assert mgr.get(s["id"]) is None

    def test_access_denied(self, tmp_storage):
        mgr = MaintenanceSchedulingManager(tmp_storage, {})
        with pytest.raises(AuthenticationError):
            mgr.list_items()

    def test_list_items(self, tmp_storage, default_config):
        mgr = MaintenanceSchedulingManager(tmp_storage, default_config)
        mgr.create(
            {
                "vehicle_id": "v-001",
                "maintenance_type": "oil_change",
                "scheduled_date": "2025-06-01",
                "priority": "high",
            }
        )
        items = mgr.list_items()
        assert len(items) == 1
