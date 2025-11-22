"""Manager for maintenance schedules operations."""

from .base_manager import BaseManager
from .constants import MAINTENANCE_PRIORITIES
from .exceptions import NotFoundError, ValidationError


class MaintenanceSchedulingManager(BaseManager):
    """Manage maintenance schedules."""

    COLLECTION_NAME = "maintenance_schedules"

    def _validate_data(self, data: dict) -> None:
        """Validate input data before creation."""
        required = {
            "maintenance_type",
            "priority",
            "scheduled_date",
            "vehicle_id",
        }
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("maintenance_type", "")) > 100:
            raise ValidationError("maintenance_type too long (max 100)")
        if len(data.get("description", "")) > 500:
            raise ValidationError("description too long (max 500)")
        if len(data.get("mechanic", "")) > 200:
            raise ValidationError("mechanic too long (max 200)")
        if len(data.get("facility", "")) > 200:
            raise ValidationError("facility too long (max 200)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        """Return fields allowed in update()."""
        return {
            "completed_date",
            "description",
            "estimated_cost",
            "facility",
            "maintenance_type",
            "mechanic",
            "mileage_trigger",
            "notes",
            "priority",
            "scheduled_date",
            "tags",
            "vehicle_id",
        }

    def complete_maintenance(self, schedule_id: str, completion_notes: str = "") -> dict:
        """Mark a maintenance schedule as completed."""
        from .utils import current_timestamp

        with self._guarded_write("complete_maintenance", schedule_id) as items:
            schedule = next((s for s in items if s["id"] == schedule_id), None)
            if not schedule:
                raise NotFoundError(f"Schedule {schedule_id} not found")
            schedule["completed_date"] = current_timestamp()
            schedule["completion_notes"] = completion_notes
            schedule["updated_at"] = current_timestamp()
        self._audit(
            "complete_maintenance",
            schedule_id,
            {"completion_notes": completion_notes},
        )
        return schedule

    def get_by_vehicle(self, vehicle_id: str) -> list[dict]:
        """Get records by vehicle_id."""
        items = self.list_unbound()
        return [i for i in items if i.get("vehicle_id") == vehicle_id]

    def get_by_priority(self, priority: str, strict: bool = False) -> list[dict]:
        """Get maintenance schedules filtered by priority."""
        if strict and priority not in MAINTENANCE_PRIORITIES:
            raise ValidationError(f"Unknown priority: {priority}. Valid: {MAINTENANCE_PRIORITIES}")
        items = self.list_unbound()
        return [s for s in items if s.get("priority") == priority]

    def get_overdue(self) -> list[dict]:
        """Get overdue maintenance schedules."""
        from .utils import current_timestamp

        now = current_timestamp()
        items = self.list_unbound()
        return [s for s in items if s.get("scheduled_date", "") < now and s.get("completed_date") is None]

    def reschedule(self, schedule_id: str, new_date: str) -> dict:
        """Reschedule a maintenance appointment."""
        from .utils import current_timestamp

        with self._guarded_write("reschedule", schedule_id) as items:
            schedule = next((s for s in items if s["id"] == schedule_id), None)
            if not schedule:
                raise NotFoundError(f"Schedule {schedule_id} not found")
            schedule["scheduled_date"] = new_date
            schedule["updated_at"] = current_timestamp()
        self._audit("reschedule", schedule_id, {"new_date": new_date})
        return schedule
