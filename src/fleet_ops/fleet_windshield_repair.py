"""Fleet domain module: FleetWindshieldRepairManager."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetWindshieldRepairManager(BaseManager):
    """Manager for fleet windshield repair operations."""

    COLLECTION_NAME = "fleet_windshield_repair"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"damage_location", "damage_type", "severity", "vehicle_id"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("vehicle_id", "")) > 50:
            raise ValidationError("vehicle_id too long (max 50)")
        if len(data.get("damage_type", "")) > 100:
            raise ValidationError("damage_type too long (max 100)")
        if len(data.get("damage_location", "")) > 100:
            raise ValidationError("damage_location too long (max 100)")
        if len(data.get("severity", "")) > 20:
            raise ValidationError("severity too long (max 20)")
        if len(data.get("repair_method", "")) > 100:
            raise ValidationError("repair_method too long (max 100)")
        if len(data.get("technician_name", "")) > 100:
            raise ValidationError("technician_name too long (max 100)")
        if len(data.get("glass_manufacturer", "")) > 200:
            raise ValidationError("glass_manufacturer too long (max 200)")
        if len(data.get("part_number", "")) > 50:
            raise ValidationError("part_number too long (max 50)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        return {
            "completed_date",
            "cost",
            "damage_location",
            "damage_type",
            "glass_manufacturer",
            "notes",
            "part_number",
            "repair_method",
            "scheduled_date",
            "severity",
            "tags",
            "technician_name",
            "vehicle_id",
            "warranty_covered",
        }

    def complete_repair(self, repair_id: str, cost: float) -> dict:
        if cost < 0:
            raise ValidationError("Cost cannot be negative")
        with self._guarded_write("complete_repair", repair_id) as items:
            item = next((i for i in items if i["id"] == repair_id), None)
            if not item:
                raise NotFoundError(f"FleetWindshieldRepairManager item {repair_id} not found")
            item["cost"] = cost
            item["completed_date"] = current_timestamp()
            item["updated_at"] = current_timestamp()
        self._audit("complete_repair", repair_id, {"cost": cost})
        return item

    def get_repairs_by_vehicle(self, vehicle_id: str) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if i.get("vehicle_id") == vehicle_id]

    def get_pending_repairs(self) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if not i.get("completed_date")]

    def calculate_total_repair_cost(self) -> float:
        items = self.list_unbound()
        return sum(i.get("cost", 0) for i in items if isinstance(i.get("cost"), (int, float)))

    def get_warranty_claims(self) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if i.get("warranty_covered")]
