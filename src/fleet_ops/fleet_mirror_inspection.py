"""Fleet domain module: FleetMirrorInspectionManager."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetMirrorInspectionManager(BaseManager):
    """Manager for fleet mirror inspection operations."""

    COLLECTION_NAME = "fleet_mirror_inspection"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"condition", "mirror_position", "mirror_type", "vehicle_id"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("vehicle_id", "")) > 50:
            raise ValidationError("vehicle_id too long (max 50)")
        if len(data.get("mirror_position", "")) > 50:
            raise ValidationError("mirror_position too long (max 50)")
        if len(data.get("mirror_type", "")) > 50:
            raise ValidationError("mirror_type too long (max 50)")
        if len(data.get("condition", "")) > 50:
            raise ValidationError("condition too long (max 50)")
        if len(data.get("adjustment_mechanism", "")) > 50:
            raise ValidationError("adjustment_mechanism too long (max 50)")
        if len(data.get("inspector_id", "")) > 50:
            raise ValidationError("inspector_id too long (max 50)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        return {
            "adjustment_mechanism",
            "auto_dimming",
            "blind_spot_indicator",
            "camera_integrated",
            "condition",
            "heated",
            "inspector_id",
            "last_replaced_date",
            "mirror_position",
            "mirror_type",
            "notes",
            "replacement_cost",
            "tags",
            "vehicle_id",
        }

    def report_damage(self, inspection_id: str, damage_description: str) -> dict:
        if len(damage_description) > 500:
            raise ValidationError("Damage description too long (max 500)")
        with self._guarded_write("report_damage", inspection_id) as items:
            item = next((i for i in items if i["id"] == inspection_id), None)
            if not item:
                raise NotFoundError(f"FleetMirrorInspectionManager item {inspection_id} not found")
            item["condition"] = "damaged"
            item["damage_description"] = damage_description
            item["damage_reported_at"] = current_timestamp()
            item["updated_at"] = current_timestamp()
        self._audit("report_damage", inspection_id, {"damage_description": damage_description})
        return item

    def get_by_vehicle(self, vehicle_id: str) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if i.get("vehicle_id") == vehicle_id]

    def get_damaged_mirrors(self) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if i.get("condition") == "damaged"]

    def get_mirrors_needing_replacement(self) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if i.get("condition") in {"damaged", "cracked", "missing"}]

    def calculate_total_replacement_cost(self) -> float:
        items = self.list_unbound()
        damaged = [i for i in items if i.get("condition") in {"damaged", "cracked", "missing"}]
        return sum(i.get("replacement_cost", 0) for i in damaged if isinstance(i.get("replacement_cost"), (int, float)))
