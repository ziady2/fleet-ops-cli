"""Fleet domain module: FleetCleaningScheduleManager."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetCleaningScheduleManager(BaseManager):
    """Manager for fleet cleaning schedule operations."""

    COLLECTION_NAME = "fleet_cleaning_schedule"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"assigned_crew", "cleaning_type", "frequency_days", "vehicle_id"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("vehicle_id", "")) > 50:
            raise ValidationError("vehicle_id too long (max 50)")
        if len(data.get("cleaning_type", "")) > 100:
            raise ValidationError("cleaning_type too long (max 100)")
        if len(data.get("assigned_crew", "")) > 100:
            raise ValidationError("assigned_crew too long (max 100)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        return {
            "assigned_crew",
            "cleaning_type",
            "cost_per_session",
            "duration_minutes",
            "frequency_days",
            "inspection_passed",
            "interior_included",
            "last_cleaned_date",
            "next_due_date",
            "notes",
            "sanitization_required",
            "supplies_used",
            "tags",
            "vehicle_id",
        }

    def record_cleaning(self, schedule_id: str, duration_minutes: int) -> dict:
        if duration_minutes <= 0:
            raise ValidationError("Duration must be positive")
        if duration_minutes > 480:
            raise ValidationError("Duration exceeds 8 hours")
        with self._guarded_write("record_cleaning", schedule_id) as items:
            item = next((i for i in items if i["id"] == schedule_id), None)
            if not item:
                raise NotFoundError(f"FleetCleaningScheduleManager item {schedule_id} not found")
            item["duration_minutes"] = duration_minutes
            item["last_cleaned_date"] = current_timestamp()
            freq = item.get("frequency_days", 7)
            if isinstance(freq, (int, float)):
                item["next_due_date"] = f"in {int(freq)} days"
            item["updated_at"] = current_timestamp()
        self._audit("record_cleaning", schedule_id, {"duration_minutes": duration_minutes})
        return item

    def get_schedules_by_vehicle(self, vehicle_id: str) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if i.get("vehicle_id") == vehicle_id]

    def get_overdue_cleanings(self) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if i.get("next_due_date") and not i.get("last_cleaned_date")]

    def calculate_avg_duration(self) -> float:
        items = self.list_unbound()
        durations = [i["duration_minutes"] for i in items if isinstance(i.get("duration_minutes"), (int, float))]
        if not durations:
            return 0.0
        return sum(durations) / len(durations)

    def calculate_total_cleaning_cost(self) -> float:
        items = self.list_unbound()
        return sum(i.get("cost_per_session", 0) for i in items if isinstance(i.get("cost_per_session"), (int, float)))
