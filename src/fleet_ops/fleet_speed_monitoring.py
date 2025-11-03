"""Fleet domain module: FleetSpeedMonitoringManager."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetSpeedMonitoringManager(BaseManager):
    """Manager for fleet speed monitoring operations."""

    COLLECTION_NAME = "fleet_speed_monitoring"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"driver_id", "speed_kmh", "speed_limit_kmh", "vehicle_id"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("vehicle_id", "")) > 50:
            raise ValidationError("vehicle_id too long (max 50)")
        if len(data.get("driver_id", "")) > 50:
            raise ValidationError("driver_id too long (max 50)")
        if len(data.get("road_type", "")) > 50:
            raise ValidationError("road_type too long (max 50)")
        if len(data.get("weather_conditions", "")) > 100:
            raise ValidationError("weather_conditions too long (max 100)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        return {
            "acknowledged",
            "alert_sent",
            "driver_id",
            "duration_seconds",
            "location_lat",
            "location_lon",
            "notes",
            "overspeed_kmh",
            "road_type",
            "speed_kmh",
            "speed_limit_kmh",
            "tags",
            "vehicle_id",
            "weather_conditions",
        }

    def acknowledge_alert(self, alert_id: str, acknowledged_by: str) -> dict:
        if len(acknowledged_by) > 100:
            raise ValidationError("Acknowledged by too long (max 100)")
        with self._guarded_write("acknowledge_alert", alert_id) as items:
            item = next((i for i in items if i["id"] == alert_id), None)
            if not item:
                raise NotFoundError(f"FleetSpeedMonitoringManager item {alert_id} not found")
            item["acknowledged"] = True
            item["acknowledged_by"] = acknowledged_by
            item["acknowledged_at"] = current_timestamp()
            item["updated_at"] = current_timestamp()
        self._audit("acknowledge_alert", alert_id, {"acknowledged_by": acknowledged_by})
        return item

    def get_alerts_by_driver(self, driver_id: str) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if i.get("driver_id") == driver_id]

    def get_unacknowledged_alerts(self) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if not i.get("acknowledged")]

    def get_severe_overspeeds(self, threshold_kmh: float = 20.0) -> list[dict]:
        items = self.list_unbound()
        return [
            i for i in items if isinstance(i.get("overspeed_kmh"), (int, float)) and i["overspeed_kmh"] >= threshold_kmh
        ]

    def calculate_avg_overspeed(self) -> float:
        items = self.list_unbound()
        vals = [i["overspeed_kmh"] for i in items if isinstance(i.get("overspeed_kmh"), (int, float))]
        if not vals:
            return 0.0
        return sum(vals) / len(vals)
