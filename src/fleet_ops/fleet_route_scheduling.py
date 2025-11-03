"""Fleet domain module: FleetRouteSchedulingManager."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetRouteSchedulingManager(BaseManager):
    """Manager for fleet route scheduling operations."""

    COLLECTION_NAME = "fleet_route_scheduling"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"departure_time", "driver_id", "route_id", "vehicle_id"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("route_id", "")) > 50:
            raise ValidationError("route_id too long (max 50)")
        if len(data.get("driver_id", "")) > 50:
            raise ValidationError("driver_id too long (max 50)")
        if len(data.get("vehicle_id", "")) > 50:
            raise ValidationError("vehicle_id too long (max 50)")
        if len(data.get("origin", "")) > 200:
            raise ValidationError("origin too long (max 200)")
        if len(data.get("destination", "")) > 200:
            raise ValidationError("destination too long (max 200)")
        if len(data.get("priority", "")) > 20:
            raise ValidationError("priority too long (max 20)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        return {
            "actual_duration_minutes",
            "arrival_time",
            "departure_time",
            "destination",
            "distance_km",
            "driver_id",
            "estimated_duration_minutes",
            "notes",
            "origin",
            "priority",
            "route_id",
            "stops_count",
            "tags",
            "vehicle_id",
        }

    def complete_route(self, schedule_id: str, actual_duration: int) -> dict:
        if actual_duration < 0:
            raise ValidationError("Duration cannot be negative")
        with self._guarded_write("complete_route", schedule_id) as items:
            item = next((i for i in items if i["id"] == schedule_id), None)
            if not item:
                raise NotFoundError(f"FleetRouteSchedulingManager item {schedule_id} not found")
            item["actual_duration_minutes"] = actual_duration
            item["arrival_time"] = current_timestamp()
            item["updated_at"] = current_timestamp()
        self._audit("complete_route", schedule_id, {"actual_duration": actual_duration})
        return item

    def get_schedules_by_driver(self, driver_id: str) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if i.get("driver_id") == driver_id]

    def get_delayed_routes(self) -> list[dict]:
        items = self.list_unbound()
        return [
            i
            for i in items
            if isinstance(i.get("actual_duration_minutes"), (int, float))
            and isinstance(i.get("estimated_duration_minutes"), (int, float))
            and i["actual_duration_minutes"] > i["estimated_duration_minutes"] * 1.2
        ]

    def calculate_on_time_rate(self) -> float:
        items = self.list_unbound()
        completed = [
            i
            for i in items
            if isinstance(i.get("actual_duration_minutes"), (int, float))
            and isinstance(i.get("estimated_duration_minutes"), (int, float))
        ]
        if not completed:
            return 0.0
        on_time = sum(1 for i in completed if i["actual_duration_minutes"] <= i["estimated_duration_minutes"] * 1.1)
        return (on_time / len(completed)) * 100

    def get_high_priority_routes(self) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if i.get("priority") in {"high", "urgent", "critical"}]
