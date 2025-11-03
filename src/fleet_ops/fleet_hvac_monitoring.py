"""Fleet domain module: FleetHvacMonitoringManager."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetHvacMonitoringManager(BaseManager):
    """Manager for fleet hvac monitoring operations."""

    COLLECTION_NAME = "fleet_hvac_monitoring"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"sensor_id", "target_temp_celsius", "vehicle_id", "zone_name"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("vehicle_id", "")) > 50:
            raise ValidationError("vehicle_id too long (max 50)")
        if len(data.get("zone_name", "")) > 100:
            raise ValidationError("zone_name too long (max 100)")
        if len(data.get("sensor_id", "")) > 50:
            raise ValidationError("sensor_id too long (max 50)")
        if len(data.get("mode", "")) > 30:
            raise ValidationError("mode too long (max 30)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        return {
            "alert_threshold",
            "compressor_status",
            "current_temp_celsius",
            "humidity_pct",
            "last_maintenance_date",
            "mode",
            "notes",
            "refrigerant_level_pct",
            "sensor_id",
            "tags",
            "target_temp_celsius",
            "vehicle_id",
            "zone_name",
        }

    def record_reading(self, zone_id: str, temp: float, humidity: float) -> dict:
        if temp < -50 or temp > 80:
            raise ValidationError("Temperature out of range (-50 to 80)")
        if humidity < 0 or humidity > 100:
            raise ValidationError("Humidity must be 0-100")
        with self._guarded_write("record_reading", zone_id) as items:
            item = next((i for i in items if i["id"] == zone_id), None)
            if not item:
                raise NotFoundError(f"FleetHvacMonitoringManager item {zone_id} not found")
            item["current_temp_celsius"] = temp
            item["humidity_pct"] = humidity
            item["last_reading_at"] = current_timestamp()
            item["updated_at"] = current_timestamp()
        self._audit("record_reading", zone_id, {"temp": temp, "humidity": humidity})
        return item

    def get_zones_above_threshold(self) -> list[dict]:
        items = self.list_unbound()
        return [
            i
            for i in items
            if isinstance(i.get("current_temp_celsius"), (int, float))
            and isinstance(i.get("target_temp_celsius"), (int, float))
            and i["current_temp_celsius"] > i["target_temp_celsius"] + i.get("alert_threshold", 5)
        ]

    def get_zones_by_vehicle(self, vehicle_id: str) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if i.get("vehicle_id") == vehicle_id]

    def calculate_avg_temperature(self) -> float:
        items = self.list_unbound()
        temps = [i["current_temp_celsius"] for i in items if isinstance(i.get("current_temp_celsius"), (int, float))]
        if not temps:
            return 0.0
        return sum(temps) / len(temps)
