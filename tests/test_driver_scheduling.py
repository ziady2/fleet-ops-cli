import pytest

from fleet_ops.driver_scheduling import DriverSchedulingManager
from fleet_ops.exceptions import (
    AuthenticationError,
    NotFoundError,
    SchedulingConflictError,
    ValidationError,
)


class TestDriverScheduling:
    def test_create(self, tmp_storage, default_config):
        mgr = DriverSchedulingManager(tmp_storage, default_config)
        s = mgr.create(
            {
                "driver_id": "d-001",
                "shift_start": "2025-06-01T08:00:00Z",
                "shift_end": "2025-06-01T16:00:00Z",
                "schedule_type": "regular",
            }
        )
        assert s["driver_id"] == "d-001"
        assert "id" in s
        assert "created_at" in s

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = DriverSchedulingManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"driver_id": "X"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = DriverSchedulingManager(tmp_storage, default_config)
        s = mgr.create(
            {
                "driver_id": "d-001",
                "shift_start": "2025-06-01T08:00:00Z",
                "shift_end": "2025-06-01T16:00:00Z",
                "schedule_type": "regular",
            }
        )
        with pytest.raises(ValueError, match="protected"):
            mgr.update(s["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = DriverSchedulingManager(tmp_storage, default_config)
        s = mgr.create(
            {
                "driver_id": "d-001",
                "shift_start": "2025-06-01T08:00:00Z",
                "shift_end": "2025-06-01T16:00:00Z",
                "schedule_type": "regular",
            }
        )
        with pytest.raises(ValueError, match="Unknown"):
            mgr.update(s["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = DriverSchedulingManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(
                {
                    "driver_id": "d-001",
                    "shift_start": "2025-06-01T08:00:00Z",
                    "shift_end": "2025-06-01T16:00:00Z",
                    "schedule_type": "X" * 100,
                }
            )

    def test_approve_schedule(self, tmp_storage, default_config):
        mgr = DriverSchedulingManager(tmp_storage, default_config)
        s = mgr.create(
            {
                "driver_id": "d-001",
                "shift_start": "2025-06-01T08:00:00Z",
                "shift_end": "2025-06-01T16:00:00Z",
                "schedule_type": "regular",
            }
        )
        result = mgr.approve_schedule(s["id"], "Manager B")
        assert result["approved_by"] == "Manager B"

    def test_approve_schedule_not_found(self, tmp_storage, default_config):
        mgr = DriverSchedulingManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.approve_schedule("fake-id", "Manager B")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = DriverSchedulingManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = DriverSchedulingManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = DriverSchedulingManager(tmp_storage, default_config)
        mgr.create(
            {
                "driver_id": "d-001",
                "shift_start": "2025-06-01T08:00:00Z",
                "shift_end": "2025-06-01T16:00:00Z",
                "schedule_type": "regular",
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_get(self, tmp_storage, default_config):
        mgr = DriverSchedulingManager(tmp_storage, default_config)
        s = mgr.create(
            {
                "driver_id": "d-001",
                "shift_start": "2025-06-01T08:00:00Z",
                "shift_end": "2025-06-01T16:00:00Z",
                "schedule_type": "regular",
            }
        )
        found = mgr.get(s["id"])
        assert found is not None
        assert found["id"] == s["id"]

    def test_get_not_found(self, tmp_storage, default_config):
        mgr = DriverSchedulingManager(tmp_storage, default_config)
        assert mgr.get("nonexistent") is None

    def test_delete(self, tmp_storage, default_config):
        mgr = DriverSchedulingManager(tmp_storage, default_config)
        s = mgr.create(
            {
                "driver_id": "d-001",
                "shift_start": "2025-06-01T08:00:00Z",
                "shift_end": "2025-06-01T16:00:00Z",
                "schedule_type": "regular",
            }
        )
        assert mgr.delete(s["id"]) is True
        assert mgr.get(s["id"]) is None

    def test_access_denied(self, tmp_storage):
        mgr = DriverSchedulingManager(tmp_storage, {})
        with pytest.raises(AuthenticationError):
            mgr.list_items()

    def test_list_items(self, tmp_storage, default_config):
        mgr = DriverSchedulingManager(tmp_storage, default_config)
        mgr.create(
            {
                "driver_id": "d-001",
                "shift_start": "2025-06-01T08:00:00Z",
                "shift_end": "2025-06-01T16:00:00Z",
                "schedule_type": "regular",
            }
        )
        items = mgr.list_items()
        assert len(items) == 1

    def test_scheduling_conflict(self, tmp_storage, default_config):
        mgr = DriverSchedulingManager(tmp_storage, default_config)
        mgr.create(
            {
                "driver_id": "d-1",
                "schedule_type": "shift",
                "shift_start": "2024-01-01T08:00:00",
                "shift_end": "2024-01-01T16:00:00",
            }
        )
        mgr.create(
            {
                "driver_id": "d-1",
                "schedule_type": "shift",
                "shift_start": "2024-01-01T12:00:00",
                "shift_end": "2024-01-01T20:00:00",
            }
        )
        with pytest.raises(SchedulingConflictError, match="conflict"):
            mgr.check_no_conflicts("d-1")

    def test_no_conflict(self, tmp_storage, default_config):
        mgr = DriverSchedulingManager(tmp_storage, default_config)
        mgr.create(
            {
                "driver_id": "d-1",
                "schedule_type": "shift",
                "shift_start": "2024-01-01T08:00:00",
                "shift_end": "2024-01-01T16:00:00",
            }
        )
        mgr.check_no_conflicts("d-1")
