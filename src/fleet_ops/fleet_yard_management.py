"""Fleet domain module: FleetYardManagementManager."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetYardManagementManager(BaseManager):
    """Manager for fleet yard management operations."""

    COLLECTION_NAME = "fleet_yard_management"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"location", "total_spots", "yard_name", "yard_type"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("yard_name", "")) > 200:
            raise ValidationError("yard_name too long (max 200)")
        if len(data.get("location", "")) > 300:
            raise ValidationError("location too long (max 300)")
        if len(data.get("yard_type", "")) > 50:
            raise ValidationError("yard_type too long (max 50)")
        if len(data.get("manager_name", "")) > 100:
            raise ValidationError("manager_name too long (max 100)")
        if len(data.get("operating_hours", "")) > 50:
            raise ValidationError("operating_hours too long (max 50)")
        if len(data.get("surface_type", "")) > 50:
            raise ValidationError("surface_type too long (max 50)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        return {
            "available_spots",
            "has_charging",
            "has_wash_bay",
            "location",
            "manager_name",
            "notes",
            "occupied_spots",
            "operating_hours",
            "security_level",
            "surface_type",
            "tags",
            "total_spots",
            "yard_name",
            "yard_type",
        }

    def update_occupancy(self, yard_id: str, occupied: int) -> dict:
        if occupied < 0:
            raise ValidationError("Occupied spots cannot be negative")
        with self._guarded_write("update_occupancy", yard_id) as items:
            item = next((i for i in items if i["id"] == yard_id), None)
            if not item:
                raise NotFoundError(f"FleetYardManagementManager item {yard_id} not found")
            total = item.get("total_spots", 0)
            if occupied > total:
                raise ValidationError("Occupied exceeds total spots")
            item["occupied_spots"] = occupied
            item["available_spots"] = total - occupied
            item["updated_at"] = current_timestamp()
        self._audit("update_occupancy", yard_id, {"occupied": occupied})
        return item

    def get_yards_with_availability(self) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if isinstance(i.get("available_spots"), (int, float)) and i["available_spots"] > 0]

    def get_yards_by_type(self, yard_type: str) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if i.get("yard_type") == yard_type]

    def calculate_total_capacity(self) -> int:
        items = self.list_unbound()
        return sum(i.get("total_spots", 0) for i in items if isinstance(i.get("total_spots"), (int, float)))

    def calculate_utilization_rate(self) -> float:
        items = self.list_unbound()
        total = sum(i.get("total_spots", 0) for i in items if isinstance(i.get("total_spots"), (int, float)))
        occupied = sum(i.get("occupied_spots", 0) for i in items if isinstance(i.get("occupied_spots"), (int, float)))
        if total == 0:
            return 0.0
        return (occupied / total) * 100
