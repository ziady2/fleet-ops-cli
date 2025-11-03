"""Fleet domain module: FleetOvernightParkingManager."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetOvernightParkingManager(BaseManager):
    """Manager for fleet overnight parking operations."""

    COLLECTION_NAME = "fleet_overnight_parking"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"check_in_time", "driver_id", "parking_location", "vehicle_id"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("vehicle_id", "")) > 50:
            raise ValidationError("vehicle_id too long (max 50)")
        if len(data.get("driver_id", "")) > 50:
            raise ValidationError("driver_id too long (max 50)")
        if len(data.get("parking_location", "")) > 300:
            raise ValidationError("parking_location too long (max 300)")
        if len(data.get("parking_type", "")) > 50:
            raise ValidationError("parking_type too long (max 50)")
        if len(data.get("reservation_number", "")) > 50:
            raise ValidationError("reservation_number too long (max 50)")
        if len(data.get("approved_by", "")) > 100:
            raise ValidationError("approved_by too long (max 100)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        return {
            "approved_by",
            "check_in_time",
            "check_out_time",
            "cost_per_night",
            "driver_id",
            "has_power_hookup",
            "has_restroom",
            "notes",
            "parking_location",
            "parking_type",
            "reservation_number",
            "security_level",
            "tags",
            "vehicle_id",
        }

    def check_out(self, parking_id: str, actual_cost: float) -> dict:
        if actual_cost < 0:
            raise ValidationError("Cost cannot be negative")
        with self._guarded_write("check_out", parking_id) as items:
            item = next((i for i in items if i["id"] == parking_id), None)
            if not item:
                raise NotFoundError(f"FleetOvernightParkingManager item {parking_id} not found")
            item["check_out_time"] = current_timestamp()
            item["cost_per_night"] = actual_cost
            item["updated_at"] = current_timestamp()
        self._audit("check_out", parking_id, {"actual_cost": actual_cost})
        return item

    def get_active_parkings(self) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if not i.get("check_out_time")]

    def get_parkings_by_driver(self, driver_id: str) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if i.get("driver_id") == driver_id]

    def calculate_total_parking_cost(self) -> float:
        items = self.list_unbound()
        return sum(i.get("cost_per_night", 0) for i in items if isinstance(i.get("cost_per_night"), (int, float)))

    def get_parkings_with_power(self) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if i.get("has_power_hookup")]
