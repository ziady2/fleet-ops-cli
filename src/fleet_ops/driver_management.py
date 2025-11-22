"""Manager for drivers operations."""

from .base_manager import BaseManager
from .constants import DRIVER_STATUSES
from .exceptions import NotFoundError, ValidationError


class DriverManagementManager(BaseManager):
    """Manage drivers."""

    COLLECTION_NAME = "drivers"

    def _validate_data(self, data: dict) -> None:
        """Validate input data before creation."""
        required = {"license_number", "license_type", "name", "phone"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("name", "")) > 200:
            raise ValidationError("name too long (max 200)")
        if len(data.get("license_number", "")) > 50:
            raise ValidationError("license_number too long (max 50)")
        if len(data.get("phone", "")) > 20:
            raise ValidationError("phone too long (max 20)")
        if len(data.get("email", "")) > 200:
            raise ValidationError("email too long (max 200)")
        if len(data.get("address", "")) > 500:
            raise ValidationError("address too long (max 500)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        """Return fields allowed in update()."""
        return {
            "address",
            "assigned_vehicle",
            "certifications",
            "date_of_birth",
            "driver_status",
            "email",
            "emergency_contact",
            "hire_date",
            "license_number",
            "license_type",
            "name",
            "notes",
            "phone",
            "tags",
        }

    def assign_vehicle(self, driver_id: str, vehicle_id: str) -> dict:
        """Assign a vehicle to a driver."""
        from .utils import current_timestamp

        with self._guarded_write("assign_vehicle", driver_id) as items:
            driver = next((d for d in items if d["id"] == driver_id), None)
            if not driver:
                raise NotFoundError(f"Driver {driver_id} not found")
            driver["assigned_vehicle"] = vehicle_id
            driver["updated_at"] = current_timestamp()
        self._audit("assign_vehicle", driver_id, {"vehicle_id": vehicle_id})
        return driver

    def get_by_license(self, license_number: str) -> dict | None:
        """Find a driver by license number."""
        items = self.list_unbound()
        return next(
            (d for d in items if d.get("license_number") == license_number),
            None,
        )

    def get_active_drivers(self) -> list[dict]:
        """Get all active drivers."""
        items = self.list_unbound()
        return [d for d in items if d.get("driver_status") == "active"]

    def get_by_status(self, driver_status: str) -> list[dict]:
        """Get drivers filtered by status."""
        if driver_status not in DRIVER_STATUSES:
            raise ValidationError(f"Invalid driver_status: {driver_status}")
        items = self.list_unbound()
        return [d for d in items if d.get("driver_status") == driver_status]

    def update_contact(self, driver_id: str, phone: str) -> dict:
        """Update driver contact information."""
        from .validators import validate_string_length

        validate_string_length(phone, "phone", 20)
        from .utils import current_timestamp

        with self._guarded_write("update_contact", driver_id) as items:
            driver = next((d for d in items if d["id"] == driver_id), None)
            if not driver:
                raise NotFoundError(f"Driver {driver_id} not found")
            driver["phone"] = phone
            driver["updated_at"] = current_timestamp()
        self._audit("update_contact", driver_id, {"phone": phone})
        return driver
