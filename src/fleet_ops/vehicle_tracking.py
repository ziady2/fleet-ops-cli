"""Manager for vehicles operations."""

from .base_manager import BaseManager
from .constants import VEHICLE_TYPES
from .exceptions import (
    AuthorizationError,
    DuplicateError,
    NotFoundError,
    ValidationError,
)


class VehicleTrackingManager(BaseManager):
    """Manage vehicles."""

    COLLECTION_NAME = "vehicles"

    def _validate_data(self, data: dict) -> None:
        """Validate input data before creation."""
        required = {"make", "model", "plate_number", "vehicle_type"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("plate_number", "")) > 20:
            raise ValidationError("plate_number too long (max 20)")
        if len(data.get("make", "")) > 100:
            raise ValidationError("make too long (max 100)")
        if len(data.get("model", "")) > 100:
            raise ValidationError("model too long (max 100)")
        if len(data.get("color", "")) > 50:
            raise ValidationError("color too long (max 50)")
        if len(data.get("vin", "")) > 50:
            raise ValidationError("vin too long (max 50)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        """Return fields allowed in update()."""
        return {
            "assigned_driver",
            "capacity",
            "color",
            "fuel_type",
            "location",
            "make",
            "mileage",
            "model",
            "notes",
            "plate_number",
            "tags",
            "vehicle_type",
            "vin",
            "year",
        }

    def assign_driver(self, vehicle_id: str, driver_id: str) -> dict:
        """Assign a driver to a vehicle."""
        from .utils import current_timestamp

        with self._guarded_write("assign_driver", vehicle_id) as items:
            vehicle = next((v for v in items if v["id"] == vehicle_id), None)
            if not vehicle:
                raise NotFoundError(f"Vehicle {vehicle_id} not found")
            vehicle["assigned_driver"] = driver_id
            vehicle["updated_at"] = current_timestamp()
        self._audit("assign_driver", vehicle_id, {"driver_id": driver_id})
        return vehicle

    def get_by_plate(self, plate: str) -> dict | None:
        """Find a vehicle by its plate number."""
        items = self.list_unbound()
        return next((v for v in items if v.get("plate_number") == plate), None)

    def get_vehicles_by_type(self, vehicle_type: str, strict: bool = False) -> list[dict]:
        """Get vehicles filtered by type."""
        if strict and vehicle_type not in VEHICLE_TYPES:
            raise ValidationError(f"Unknown vehicle_type: {vehicle_type}. Valid: {VEHICLE_TYPES}")
        items = self.list_unbound()
        return [v for v in items if v.get("vehicle_type") == vehicle_type]

    def update_mileage(self, vehicle_id: str, mileage: float) -> dict:
        """Update vehicle mileage."""
        if mileage < 0:
            raise ValidationError("Mileage cannot be negative")
        from .utils import current_timestamp

        with self._guarded_write("update_mileage", vehicle_id) as items:
            vehicle = next((v for v in items if v["id"] == vehicle_id), None)
            if not vehicle:
                raise NotFoundError(f"Vehicle {vehicle_id} not found")
            vehicle["mileage"] = mileage
            vehicle["updated_at"] = current_timestamp()
        self._audit("update_mileage", vehicle_id, {"mileage": mileage})
        return vehicle

    def create_unique(self, data: dict) -> dict:
        """Create a vehicle, raising DuplicateError if plate exists."""
        existing = self.get_by_plate(data.get("plate_number", ""))
        if existing:
            raise DuplicateError(f"Vehicle with plate {data['plate_number']} already exists")
        return self.create(data)

    def decommission(self, vehicle_id: str, reason: str = "") -> dict:
        """Decommission a vehicle. Requires admin-level access."""
        if self.config.get("role") == "viewer":
            raise AuthorizationError("Viewers cannot decommission vehicles")
        from .utils import current_timestamp

        with self._guarded_write("decommission", vehicle_id) as items:
            vehicle = next((v for v in items if v["id"] == vehicle_id), None)
            if not vehicle:
                raise NotFoundError(f"Vehicle {vehicle_id} not found")
            vehicle["decommissioned"] = True
            vehicle["decommission_reason"] = reason
            vehicle["updated_at"] = current_timestamp()
        self._audit("decommission", vehicle_id, {"reason": reason})
        return vehicle
