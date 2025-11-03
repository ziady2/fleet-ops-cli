"""Fleet domain module: FleetAccessoryTrackingManager."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetAccessoryTrackingManager(BaseManager):
    """Manager for fleet accessory tracking operations."""

    COLLECTION_NAME = "fleet_accessory_tracking"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"accessory_name", "assigned_vehicle_id", "category", "serial_number"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("accessory_name", "")) > 200:
            raise ValidationError("accessory_name too long (max 200)")
        if len(data.get("category", "")) > 100:
            raise ValidationError("category too long (max 100)")
        if len(data.get("serial_number", "")) > 100:
            raise ValidationError("serial_number too long (max 100)")
        if len(data.get("assigned_vehicle_id", "")) > 50:
            raise ValidationError("assigned_vehicle_id too long (max 50)")
        if len(data.get("manufacturer", "")) > 200:
            raise ValidationError("manufacturer too long (max 200)")
        if len(data.get("model_number", "")) > 100:
            raise ValidationError("model_number too long (max 100)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        return {
            "accessory_name",
            "assigned_vehicle_id",
            "category",
            "condition",
            "last_inspection_date",
            "manufacturer",
            "model_number",
            "notes",
            "purchase_cost",
            "purchase_date",
            "replacement_due",
            "serial_number",
            "tags",
            "warranty_expiry",
        }

    def reassign_accessory(self, accessory_id: str, new_vehicle_id: str) -> dict:
        if len(new_vehicle_id) > 50:
            raise ValidationError("Vehicle ID too long (max 50)")
        with self._guarded_write("reassign_accessory", accessory_id) as items:
            item = next((i for i in items if i["id"] == accessory_id), None)
            if not item:
                raise NotFoundError(f"FleetAccessoryTrackingManager item {accessory_id} not found")
            item["assigned_vehicle_id"] = new_vehicle_id
            item["reassigned_at"] = current_timestamp()
            item["updated_at"] = current_timestamp()
        self._audit("reassign_accessory", accessory_id, {"new_vehicle_id": new_vehicle_id})
        return item

    def get_accessories_by_vehicle(self, vehicle_id: str) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if i.get("assigned_vehicle_id") == vehicle_id]

    def get_accessories_by_category(self, category: str) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if i.get("category") == category]

    def get_warranty_expired(self) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if i.get("warranty_expiry") and i.get("condition") != "replaced"]

    def calculate_total_asset_value(self) -> float:
        items = self.list_unbound()
        return sum(i.get("purchase_cost", 0) for i in items if isinstance(i.get("purchase_cost"), (int, float)))
