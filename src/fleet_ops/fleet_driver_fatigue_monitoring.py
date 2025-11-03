"""Fleet domain module: FleetDriverFatigueMonitoringManager."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetDriverFatigueMonitoringManager(BaseManager):
    """Manager for fleet driver fatigue operations."""

    COLLECTION_NAME = "fleet_driver_fatigue"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"driver_id", "max_hours", "shift_start", "vehicle_id"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("driver_id", "")) > 50:
            raise ValidationError("driver_id too long (max 50)")
        if len(data.get("vehicle_id", "")) > 50:
            raise ValidationError("vehicle_id too long (max 50)")
        if len(data.get("shift_start", "")) > 30:
            raise ValidationError("shift_start too long (max 30)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        return {
            "alerts_count",
            "driver_id",
            "eye_closure_events",
            "fatigue_score",
            "hours_driven",
            "lane_departure_count",
            "last_rest_at",
            "max_hours",
            "notes",
            "rest_periods_count",
            "shift_start",
            "tags",
            "vehicle_id",
        }

    def record_fatigue_event(self, monitoring_id: str, event_type: str) -> dict:
        valid_events = {"eye_closure", "lane_departure", "yawning", "head_nod"}
        if event_type not in valid_events:
            raise ValidationError(f"Invalid event type: {event_type}")
        with self._guarded_write("record_fatigue_event", monitoring_id) as items:
            item = next((i for i in items if i["id"] == monitoring_id), None)
            if not item:
                raise NotFoundError(f"FleetDriverFatigueMonitoringManager item {monitoring_id} not found")
            item["alerts_count"] = item.get("alerts_count", 0) + 1
            if event_type == "eye_closure":
                item["eye_closure_events"] = item.get("eye_closure_events", 0) + 1
            elif event_type == "lane_departure":
                item["lane_departure_count"] = item.get("lane_departure_count", 0) + 1
            item["last_event_at"] = current_timestamp()
            item["updated_at"] = current_timestamp()
        self._audit("record_fatigue_event", monitoring_id, {"event_type": event_type})
        return item

    def get_high_fatigue_drivers(self, threshold: int = 70) -> list[dict]:
        items = self.list_unbound()
        return [
            i for i in items if isinstance(i.get("fatigue_score"), (int, float)) and i["fatigue_score"] >= threshold
        ]

    def get_sessions_by_driver(self, driver_id: str) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if i.get("driver_id") == driver_id]

    def calculate_avg_fatigue_score(self) -> float:
        items = self.list_unbound()
        scores = [i["fatigue_score"] for i in items if isinstance(i.get("fatigue_score"), (int, float))]
        if not scores:
            return 0.0
        return sum(scores) / len(scores)

    def get_overtime_sessions(self) -> list[dict]:
        items = self.list_unbound()
        return [
            i
            for i in items
            if isinstance(i.get("hours_driven"), (int, float))
            and isinstance(i.get("max_hours"), (int, float))
            and i["hours_driven"] > i["max_hours"]
        ]
