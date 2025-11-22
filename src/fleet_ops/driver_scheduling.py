"""Manager for driver schedules operations."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, SchedulingConflictError, ValidationError


class DriverSchedulingManager(BaseManager):
    """Manage driver schedules."""

    COLLECTION_NAME = "driver_schedules"

    def _validate_data(self, data: dict) -> None:
        """Validate input data before creation."""
        required = {"driver_id", "schedule_type", "shift_end", "shift_start"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("schedule_type", "")) > 50:
            raise ValidationError("schedule_type too long (max 50)")
        if len(data.get("approved_by", "")) > 200:
            raise ValidationError("approved_by too long (max 200)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        """Return fields allowed in update()."""
        return {
            "approved_by",
            "break_duration_minutes",
            "driver_id",
            "notes",
            "overtime_hours",
            "route_id",
            "schedule_status",
            "schedule_type",
            "shift_end",
            "shift_start",
            "tags",
            "vehicle_id",
        }

    def get_by_driver(self, driver_id: str) -> list[dict]:
        """Get records by driver_id."""
        items = self.list_unbound()
        return [i for i in items if i.get("driver_id") == driver_id]

    def approve_schedule(self, schedule_id: str, approver: str) -> dict:
        """Approve a driver schedule."""
        from .utils import current_timestamp

        with self._guarded_write("approve_schedule", schedule_id) as items:
            schedule = next((s for s in items if s["id"] == schedule_id), None)
            if not schedule:
                raise NotFoundError(f"Schedule {schedule_id} not found")
            schedule["approved_by"] = approver
            schedule["schedule_status"] = "approved"
            schedule["updated_at"] = current_timestamp()
        self._audit(
            "approve_schedule",
            schedule_id,
            {"approver": approver},
        )
        return schedule

    def get_conflicts(self, driver_id: str) -> list[dict]:
        """Get scheduling conflicts for a driver."""
        items = self.list_unbound()
        driver_schedules = [s for s in items if s.get("driver_id") == driver_id]
        conflicts = []
        for i, s1 in enumerate(driver_schedules):
            for s2 in driver_schedules[i + 1 :]:
                if s1.get("shift_start", "") < s2.get("shift_end", "") and s1.get("shift_end", "") > s2.get(
                    "shift_start", ""
                ):
                    conflicts.append({"schedule_1": s1["id"], "schedule_2": s2["id"]})
        return conflicts

    def check_no_conflicts(self, driver_id: str) -> None:
        """Raise SchedulingConflictError if the driver has scheduling conflicts."""
        conflicts = self.get_conflicts(driver_id)
        if conflicts:
            raise SchedulingConflictError(f"Driver {driver_id} has {len(conflicts)} scheduling conflict(s)")
