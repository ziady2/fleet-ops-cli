"""Fleet domain module: FleetWiperInspectionManager."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetWiperInspectionManager(BaseManager):
    """Manager for fleet wiper inspection operations."""

    COLLECTION_NAME = "fleet_wiper_inspection"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"blade_condition", "inspection_date", "vehicle_id", "wiper_position"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("vehicle_id", "")) > 50:
            raise ValidationError("vehicle_id too long (max 50)")
        if len(data.get("wiper_position", "")) > 30:
            raise ValidationError("wiper_position too long (max 30)")
        if len(data.get("blade_condition", "")) > 50:
            raise ValidationError("blade_condition too long (max 50)")
        if len(data.get("blade_type", "")) > 50:
            raise ValidationError("blade_type too long (max 50)")
        if len(data.get("arm_condition", "")) > 50:
            raise ValidationError("arm_condition too long (max 50)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        return {
            "arm_condition",
            "blade_condition",
            "blade_length_mm",
            "blade_type",
            "inspection_date",
            "last_replaced_date",
            "motor_functional",
            "notes",
            "replacement_interval_days",
            "streak_free",
            "tags",
            "vehicle_id",
            "washer_fluid_level_pct",
            "wiper_position",
        }

    def replace_blade(self, inspection_id: str, new_blade_type: str) -> dict:
        if len(new_blade_type) > 50:
            raise ValidationError("Blade type too long (max 50)")
        with self._guarded_write("replace_blade", inspection_id) as items:
            item = next((i for i in items if i["id"] == inspection_id), None)
            if not item:
                raise NotFoundError(f"FleetWiperInspectionManager item {inspection_id} not found")
            item["blade_type"] = new_blade_type
            item["blade_condition"] = "new"
            item["last_replaced_date"] = current_timestamp()
            item["streak_free"] = True
            item["updated_at"] = current_timestamp()
        self._audit("replace_blade", inspection_id, {"new_blade_type": new_blade_type})
        return item

    def get_by_vehicle(self, vehicle_id: str) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if i.get("vehicle_id") == vehicle_id]

    def get_worn_blades(self) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if i.get("blade_condition") in {"worn", "damaged", "cracked"}]

    def get_streaking_wipers(self) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if i.get("streak_free") is False]

    def get_low_washer_fluid(self, threshold_pct: float = 20.0) -> list[dict]:
        items = self.list_unbound()
        return [
            i
            for i in items
            if isinstance(i.get("washer_fluid_level_pct"), (int, float)) and i["washer_fluid_level_pct"] < threshold_pct
        ]
