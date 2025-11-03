"""Fleet domain module: FleetRelayPlanningManager."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetRelayPlanningManager(BaseManager):
    """Manager for fleet relay planning operations."""

    COLLECTION_NAME = "fleet_relay_planning"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"origin", "relay_count", "route_id", "total_distance_km"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("route_id", "")) > 50:
            raise ValidationError("route_id too long (max 50)")
        if len(data.get("origin", "")) > 200:
            raise ValidationError("origin too long (max 200)")
        if len(data.get("destination", "")) > 200:
            raise ValidationError("destination too long (max 200)")
        if len(data.get("trailer_id", "")) > 50:
            raise ValidationError("trailer_id too long (max 50)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        return {
            "actual_total_hours",
            "destination",
            "drivers_assigned",
            "estimated_total_hours",
            "handoff_time_minutes",
            "notes",
            "origin",
            "relay_count",
            "relay_points",
            "route_id",
            "tags",
            "total_distance_km",
            "trailer_id",
        }

    def record_handoff(self, plan_id: str, handoff_minutes: int) -> dict:
        if handoff_minutes < 0:
            raise ValidationError("Handoff time cannot be negative")
        if handoff_minutes > 480:
            raise ValidationError("Handoff time exceeds 8 hours")
        with self._guarded_write("record_handoff", plan_id) as items:
            item = next((i for i in items if i["id"] == plan_id), None)
            if not item:
                raise NotFoundError(f"FleetRelayPlanningManager item {plan_id} not found")
            item["handoff_time_minutes"] = handoff_minutes
            item["last_handoff_at"] = current_timestamp()
            item["updated_at"] = current_timestamp()
        self._audit("record_handoff", plan_id, {"handoff_minutes": handoff_minutes})
        return item

    def get_plans_by_route(self, route_id: str) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if i.get("route_id") == route_id]

    def get_long_distance_plans(self, min_km: float = 1000.0) -> list[dict]:
        items = self.list_unbound()
        return [
            i
            for i in items
            if isinstance(i.get("total_distance_km"), (int, float)) and i["total_distance_km"] >= min_km
        ]

    def calculate_avg_handoff_time(self) -> float:
        items = self.list_unbound()
        times = [i["handoff_time_minutes"] for i in items if isinstance(i.get("handoff_time_minutes"), (int, float))]
        if not times:
            return 0.0
        return sum(times) / len(times)

    def get_delayed_relays(self) -> list[dict]:
        items = self.list_unbound()
        return [
            i
            for i in items
            if isinstance(i.get("actual_total_hours"), (int, float))
            and isinstance(i.get("estimated_total_hours"), (int, float))
            and i["actual_total_hours"] > i["estimated_total_hours"] * 1.15
        ]
