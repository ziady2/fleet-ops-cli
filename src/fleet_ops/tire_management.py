"""Manager for tires operations."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError


class TireManagementManager(BaseManager):
    """Manage tires."""

    COLLECTION_NAME = "tires"

    def _validate_data(self, data: dict) -> None:
        """Validate input data before creation."""
        required = {"brand", "serial_number", "size", "vehicle_id"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("serial_number", "")) > 100:
            raise ValidationError("serial_number too long (max 100)")
        if len(data.get("brand", "")) > 100:
            raise ValidationError("brand too long (max 100)")
        if len(data.get("size", "")) > 20:
            raise ValidationError("size too long (max 20)")
        if len(data.get("position", "")) > 20:
            raise ValidationError("position too long (max 20)")
        if len(data.get("condition", "")) > 50:
            raise ValidationError("condition too long (max 50)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        """Return fields allowed in update()."""
        return {
            "brand",
            "condition",
            "install_date",
            "max_mileage",
            "mileage_at_install",
            "notes",
            "position",
            "pressure_psi",
            "retreadable",
            "serial_number",
            "size",
            "tags",
            "tread_depth_mm",
            "vehicle_id",
        }

    def update_tread_depth(self, tire_id: str, tread_depth: float) -> dict:
        """Update tire tread depth measurement."""
        if tread_depth < 0:
            raise ValidationError("Tread depth cannot be negative")
        from .utils import current_timestamp

        with self._guarded_write("update_tread_depth", tire_id) as items:
            tire = next((t for t in items if t["id"] == tire_id), None)
            if not tire:
                raise NotFoundError(f"Tire {tire_id} not found")
            tire["tread_depth_mm"] = tread_depth
            tire["updated_at"] = current_timestamp()
        self._audit(
            "update_tread_depth",
            tire_id,
            {"tread_depth": tread_depth},
        )
        return tire

    def get_by_vehicle(self, vehicle_id: str) -> list[dict]:
        """Get records by vehicle_id."""
        items = self.list_unbound()
        return [i for i in items if i.get("vehicle_id") == vehicle_id]

    def get_worn_tires(self, min_tread: float = 3.0) -> list[dict]:
        """Get tires with tread depth below threshold."""
        items = self.list_unbound()
        return [t for t in items if t.get("tread_depth_mm", 999) < min_tread]
