"""Fleet domain module: FleetTripLoggingManager."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetTripLoggingManager(BaseManager):
    """Manager for fleet trip logging operations."""

    COLLECTION_NAME = "fleet_trip_logging"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"driver_id", "purpose", "trip_start", "vehicle_id"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("vehicle_id", "")) > 50:
            raise ValidationError("vehicle_id too long (max 50)")
        if len(data.get("driver_id", "")) > 50:
            raise ValidationError("driver_id too long (max 50)")
        if len(data.get("trip_start", "")) > 30:
            raise ValidationError("trip_start too long (max 30)")
        if len(data.get("purpose", "")) > 200:
            raise ValidationError("purpose too long (max 200)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        return {
            "distance_km",
            "driver_id",
            "end_odometer",
            "fuel_used_liters",
            "notes",
            "parking_cost",
            "passengers_count",
            "purpose",
            "start_odometer",
            "tags",
            "toll_cost",
            "trip_end",
            "trip_start",
            "vehicle_id",
        }

    def close_trip(self, trip_id: str, end_odometer: float, fuel_used: float) -> dict:
        if end_odometer < 0:
            raise ValidationError("Odometer cannot be negative")
        if fuel_used < 0:
            raise ValidationError("Fuel used cannot be negative")
        with self._guarded_write("close_trip", trip_id) as items:
            item = next((i for i in items if i["id"] == trip_id), None)
            if not item:
                raise NotFoundError(f"FleetTripLoggingManager item {trip_id} not found")
            start_odo = item.get("start_odometer", 0)
            if isinstance(start_odo, (int, float)) and end_odometer < start_odo:
                raise ValidationError("End odometer less than start")
            item["end_odometer"] = end_odometer
            item["fuel_used_liters"] = fuel_used
            item["distance_km"] = end_odometer - start_odo if isinstance(start_odo, (int, float)) else 0
            item["trip_end"] = current_timestamp()
            item["updated_at"] = current_timestamp()
        self._audit("close_trip", trip_id, {"end_odometer": end_odometer, "fuel_used": fuel_used})
        return item

    def get_trips_by_driver(self, driver_id: str) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if i.get("driver_id") == driver_id]

    def get_open_trips(self) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if not i.get("trip_end")]

    def calculate_total_distance(self) -> float:
        items = self.list_unbound()
        return sum(i.get("distance_km", 0) for i in items if isinstance(i.get("distance_km"), (int, float)))

    def calculate_fuel_efficiency(self) -> float:
        items = self.list_unbound()
        total_fuel = sum(
            i.get("fuel_used_liters", 0) for i in items if isinstance(i.get("fuel_used_liters"), (int, float))
        )
        total_km = sum(i.get("distance_km", 0) for i in items if isinstance(i.get("distance_km"), (int, float)))
        if total_km == 0:
            return 0.0
        return (total_fuel / total_km) * 100
