"""Fleet domain module: FleetSuspensionMonitoringManager."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetSuspensionMonitoringManager(BaseManager):
    """Manager for fleet suspension monitoring operations."""

    COLLECTION_NAME = "fleet_suspension_monitoring"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"axle_position", "ride_height_mm", "suspension_type", "vehicle_id"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("vehicle_id", "")) > 50:
            raise ValidationError("vehicle_id too long (max 50)")
        if len(data.get("axle_position", "")) > 30:
            raise ValidationError("axle_position too long (max 30)")
        if len(data.get("suspension_type", "")) > 50:
            raise ValidationError("suspension_type too long (max 50)")
        if len(data.get("spring_condition", "")) > 50:
            raise ValidationError("spring_condition too long (max 50)")
        if len(data.get("shock_condition", "")) > 50:
            raise ValidationError("shock_condition too long (max 50)")
        if len(data.get("bushing_condition", "")) > 50:
            raise ValidationError("bushing_condition too long (max 50)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        return {
            "air_bag_pressure_psi",
            "alignment_degrees",
            "axle_position",
            "bushing_condition",
            "last_service_date",
            "mileage_at_service",
            "notes",
            "ride_height_mm",
            "shock_condition",
            "spring_condition",
            "suspension_type",
            "tags",
            "target_height_mm",
            "vehicle_id",
        }

    def record_service(self, monitoring_id: str, service_notes: str) -> dict:
        if len(service_notes) > 1000:
            raise ValidationError("Service notes too long (max 1000)")
        with self._guarded_write("record_service", monitoring_id) as items:
            item = next((i for i in items if i["id"] == monitoring_id), None)
            if not item:
                raise NotFoundError(f"FleetSuspensionMonitoringManager item {monitoring_id} not found")
            item["last_service_date"] = current_timestamp()
            item["service_notes"] = service_notes
            item["updated_at"] = current_timestamp()
        self._audit("record_service", monitoring_id, {"service_notes_length": len(service_notes)})
        return item

    def get_by_vehicle(self, vehicle_id: str) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if i.get("vehicle_id") == vehicle_id]

    def get_height_deviations(self) -> list[dict]:
        items = self.list_unbound()
        return [
            i
            for i in items
            if isinstance(i.get("ride_height_mm"), (int, float))
            and isinstance(i.get("target_height_mm"), (int, float))
            and abs(i["ride_height_mm"] - i["target_height_mm"]) > 15
        ]

    def get_worn_components(self) -> list[dict]:
        items = self.list_unbound()
        return [
            i
            for i in items
            if i.get("spring_condition") in {"worn", "damaged"}
            or i.get("shock_condition") in {"worn", "leaking"}
            or i.get("bushing_condition") in {"worn", "cracked"}
        ]

    def calculate_avg_ride_height(self) -> float:
        items = self.list_unbound()
        vals = [i["ride_height_mm"] for i in items if isinstance(i.get("ride_height_mm"), (int, float))]
        if not vals:
            return 0.0
        return sum(vals) / len(vals)
