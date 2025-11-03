"""Fleet domain module: FleetSteeringInspectionManager."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetSteeringInspectionManager(BaseManager):
    """Manager for fleet steering inspection operations."""

    COLLECTION_NAME = "fleet_steering_inspection"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"inspection_date", "play_degrees", "steering_type", "vehicle_id"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("vehicle_id", "")) > 50:
            raise ValidationError("vehicle_id too long (max 50)")
        if len(data.get("steering_type", "")) > 50:
            raise ValidationError("steering_type too long (max 50)")
        if len(data.get("pump_condition", "")) > 50:
            raise ValidationError("pump_condition too long (max 50)")
        if len(data.get("tie_rod_condition", "")) > 50:
            raise ValidationError("tie_rod_condition too long (max 50)")
        if len(data.get("ball_joint_condition", "")) > 50:
            raise ValidationError("ball_joint_condition too long (max 50)")
        if len(data.get("rack_condition", "")) > 50:
            raise ValidationError("rack_condition too long (max 50)")
        if len(data.get("technician_id", "")) > 50:
            raise ValidationError("technician_id too long (max 50)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        return {
            "alignment_checked",
            "ball_joint_condition",
            "inspection_date",
            "max_play_degrees",
            "notes",
            "play_degrees",
            "power_steering_fluid_pct",
            "pump_condition",
            "rack_condition",
            "steering_type",
            "tags",
            "technician_id",
            "tie_rod_condition",
            "vehicle_id",
        }

    def flag_unsafe(self, inspection_id: str, unsafe_reason: str) -> dict:
        if len(unsafe_reason) > 500:
            raise ValidationError("Unsafe reason too long (max 500)")
        with self._guarded_write("flag_unsafe", inspection_id) as items:
            item = next((i for i in items if i["id"] == inspection_id), None)
            if not item:
                raise NotFoundError(f"FleetSteeringInspectionManager item {inspection_id} not found")
            item["unsafe"] = True
            item["unsafe_reason"] = unsafe_reason
            item["flagged_at"] = current_timestamp()
            item["updated_at"] = current_timestamp()
        self._audit("flag_unsafe", inspection_id, {"unsafe_reason": unsafe_reason})
        return item

    def get_by_vehicle(self, vehicle_id: str) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if i.get("vehicle_id") == vehicle_id]

    def get_unsafe_vehicles(self) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if i.get("unsafe")]

    def get_excessive_play(self) -> list[dict]:
        items = self.list_unbound()
        return [
            i
            for i in items
            if isinstance(i.get("play_degrees"), (int, float))
            and isinstance(i.get("max_play_degrees"), (int, float))
            and i["play_degrees"] > i["max_play_degrees"]
        ]

    def get_low_fluid_vehicles(self, threshold_pct: float = 30.0) -> list[dict]:
        items = self.list_unbound()
        return [
            i
            for i in items
            if isinstance(i.get("power_steering_fluid_pct"), (int, float))
            and i["power_steering_fluid_pct"] < threshold_pct
        ]
