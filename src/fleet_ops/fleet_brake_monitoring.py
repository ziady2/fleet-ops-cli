"""Fleet domain module: FleetBrakeMonitoringManager."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetBrakeMonitoringManager(BaseManager):
    """Manager for fleet brake monitoring operations."""

    COLLECTION_NAME = "fleet_brake_monitoring"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"brake_position", "inspection_date", "pad_thickness_mm", "vehicle_id"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("vehicle_id", "")) > 50:
            raise ValidationError("vehicle_id too long (max 50)")
        if len(data.get("brake_position", "")) > 30:
            raise ValidationError("brake_position too long (max 30)")
        if len(data.get("rotor_condition", "")) > 50:
            raise ValidationError("rotor_condition too long (max 50)")
        if len(data.get("brake_type", "")) > 50:
            raise ValidationError("brake_type too long (max 50)")
        if len(data.get("technician_id", "")) > 50:
            raise ValidationError("technician_id too long (max 50)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        return {
            "abs_functional",
            "brake_position",
            "brake_type",
            "fluid_level_pct",
            "inspection_date",
            "last_replaced_date",
            "mileage_at_inspection",
            "min_thickness_mm",
            "notes",
            "pad_thickness_mm",
            "rotor_condition",
            "tags",
            "technician_id",
            "vehicle_id",
        }

    def schedule_replacement(self, brake_id: str, replacement_reason: str) -> dict:
        if len(replacement_reason) > 500:
            raise ValidationError("Replacement reason too long (max 500)")
        with self._guarded_write("schedule_replacement", brake_id) as items:
            item = next((i for i in items if i["id"] == brake_id), None)
            if not item:
                raise NotFoundError(f"FleetBrakeMonitoringManager item {brake_id} not found")
            item["replacement_scheduled"] = True
            item["replacement_reason"] = replacement_reason
            item["scheduled_at"] = current_timestamp()
            item["updated_at"] = current_timestamp()
        self._audit("schedule_replacement", brake_id, {"replacement_reason": replacement_reason})
        return item

    def get_by_vehicle(self, vehicle_id: str) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if i.get("vehicle_id") == vehicle_id]

    def get_low_pad_brakes(self) -> list[dict]:
        items = self.list_unbound()
        return [
            i
            for i in items
            if isinstance(i.get("pad_thickness_mm"), (int, float))
            and isinstance(i.get("min_thickness_mm"), (int, float))
            and i["pad_thickness_mm"] <= i["min_thickness_mm"] * 1.5
        ]

    def get_pending_replacements(self) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if i.get("replacement_scheduled")]

    def calculate_avg_pad_thickness(self) -> float:
        items = self.list_unbound()
        vals = [i["pad_thickness_mm"] for i in items if isinstance(i.get("pad_thickness_mm"), (int, float))]
        if not vals:
            return 0.0
        return sum(vals) / len(vals)
