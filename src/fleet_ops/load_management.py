"""Manager for loads operations."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError


class LoadManagementManager(BaseManager):
    """Manage loads."""

    COLLECTION_NAME = "loads"

    def _validate_data(self, data: dict) -> None:
        """Validate input data before creation."""
        required = {"cargo_type", "load_number", "vehicle_id", "weight_kg"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("load_number", "")) > 100:
            raise ValidationError("load_number too long (max 100)")
        if len(data.get("cargo_type", "")) > 100:
            raise ValidationError("cargo_type too long (max 100)")
        if len(data.get("pickup_location", "")) > 200:
            raise ValidationError("pickup_location too long (max 200)")
        if len(data.get("delivery_location", "")) > 200:
            raise ValidationError("delivery_location too long (max 200)")
        if len(data.get("special_handling", "")) > 200:
            raise ValidationError("special_handling too long (max 200)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set:
        """Return fields allowed in update()."""
        return {
            "cargo_type",
            "delivery_date",
            "delivery_location",
            "load_number",
            "notes",
            "pickup_date",
            "pickup_location",
            "special_handling",
            "tags",
            "temperature_required",
            "vehicle_id",
            "volume_m3",
            "weight_kg",
        }

    def assign_vehicle(self, load_id: str, vehicle_id: str) -> dict:
        """Assign a vehicle to a load."""
        from .utils import current_timestamp

        with self._guarded_write("assign_vehicle", load_id) as items:
            load_item = next((i for i in items if i["id"] == load_id), None)
            if not load_item:
                raise NotFoundError(f"Load {load_id} not found")
            load_item["vehicle_id"] = vehicle_id
            load_item["updated_at"] = current_timestamp()
        self._audit("assign_vehicle", load_id, {"vehicle_id": vehicle_id})
        return load_item

    def get_by_vehicle(self, vehicle_id: str) -> list:
        """Get records by vehicle_id."""
        items = self.list_unbound()
        return [i for i in items if i.get("vehicle_id") == vehicle_id]

    def get_overweight_loads(self, max_weight: float) -> list:
        """Get loads exceeding the given weight."""
        items = self.list_unbound()
        return [
            l_item
            for l_item in items
            if l_item.get("weight_kg", 0) > max_weight
        ]

