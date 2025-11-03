"""Fleet domain module: FleetAxleMonitoringManager."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetAxleMonitoringManager(BaseManager):
    """Manager for fleet axle monitoring operations."""

    COLLECTION_NAME = "fleet_axle_monitoring"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"axle_position", "max_load_kg", "sensor_type", "vehicle_id"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("vehicle_id", "")) > 50:
            raise ValidationError("vehicle_id too long (max 50)")
        if len(data.get("axle_position", "")) > 30:
            raise ValidationError("axle_position too long (max 30)")
        if len(data.get("sensor_type", "")) > 50:
            raise ValidationError("sensor_type too long (max 50)")
        if len(data.get("manufacturer", "")) > 200:
            raise ValidationError("manufacturer too long (max 200)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        return {
            "axle_position",
            "current_load_kg",
            "last_inspection_date",
            "manufacturer",
            "max_load_kg",
            "notes",
            "replacement_due_km",
            "sensor_type",
            "tags",
            "temperature_celsius",
            "vehicle_id",
            "vibration_level",
            "wear_indicator",
        }

    def record_inspection(self, axle_id: str, wear_indicator: float) -> dict:
        if wear_indicator < 0 or wear_indicator > 100:
            raise ValidationError("Wear indicator must be 0-100")
        with self._guarded_write("record_inspection", axle_id) as items:
            item = next((i for i in items if i["id"] == axle_id), None)
            if not item:
                raise NotFoundError(f"FleetAxleMonitoringManager item {axle_id} not found")
            item["wear_indicator"] = wear_indicator
            item["last_inspection_date"] = current_timestamp()
            item["updated_at"] = current_timestamp()
        self._audit("record_inspection", axle_id, {"wear_indicator": wear_indicator})
        return item

    def get_by_vehicle(self, vehicle_id: str) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if i.get("vehicle_id") == vehicle_id]

    def get_high_wear_axles(self, threshold: float = 80.0) -> list[dict]:
        items = self.list_unbound()
        return [
            i for i in items if isinstance(i.get("wear_indicator"), (int, float)) and i["wear_indicator"] >= threshold
        ]

    def get_overloaded_axles(self) -> list[dict]:
        items = self.list_unbound()
        return [
            i
            for i in items
            if isinstance(i.get("current_load_kg"), (int, float))
            and isinstance(i.get("max_load_kg"), (int, float))
            and i["current_load_kg"] > i["max_load_kg"]
        ]

    def calculate_avg_wear(self) -> float:
        items = self.list_unbound()
        vals = [i["wear_indicator"] for i in items if isinstance(i.get("wear_indicator"), (int, float))]
        if not vals:
            return 0.0
        return sum(vals) / len(vals)
