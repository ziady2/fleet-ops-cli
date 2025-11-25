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

    def suspend_driver(self, driver_id: str, reason: str, duration_days: int = 30) -> dict:
        """Suspend a driver for a specified duration."""
        if len(reason) > 500:
            raise ValidationError("reason too long (max 500)")
        if duration_days < 1:
            raise ValidationError("duration_days must be positive")
        from .utils import current_timestamp

        with self._guarded_write("suspend_driver", driver_id) as items:
            driver = next((d for d in items if d["id"] == driver_id), None)
            if not driver:
                raise NotFoundError(f"Driver {driver_id} not found")
            driver["suspended"] = True
            driver["suspension_reason"] = reason
            driver["suspension_duration_days"] = duration_days
            driver["suspended_at"] = current_timestamp()
            driver["updated_at"] = current_timestamp()
        self._audit("suspend_driver", driver_id, {"reason": reason, "duration_days": duration_days})
        return driver

    def reinstate_driver(self, driver_id: str) -> dict:
        """Reinstate a suspended driver."""
        from .utils import current_timestamp

        with self._guarded_write("reinstate_driver", driver_id) as items:
            driver = next((d for d in items if d["id"] == driver_id), None)
            if not driver:
                raise NotFoundError(f"Driver {driver_id} not found")
            if not driver.get("suspended"):
                raise ValidationError(f"Driver {driver_id} is not suspended")
            driver["suspended"] = False
            driver.pop("suspension_reason", None)
            driver.pop("suspension_duration_days", None)
            driver.pop("suspended_at", None)
            driver["updated_at"] = current_timestamp()
        self._audit("reinstate_driver", driver_id, {})
        return driver

    def get_suspended_drivers(self) -> list[dict]:
        """Get all suspended drivers."""
        items = self.list_unbound()
        return [d for d in items if d.get("suspended", False)]

    def unassign_vehicle(self, driver_id: str) -> dict:
        """Remove vehicle assignment from a driver."""
        from .utils import current_timestamp

        with self._guarded_write("unassign_vehicle", driver_id) as items:
            driver = next((d for d in items if d["id"] == driver_id), None)
            if not driver:
                raise NotFoundError(f"Driver {driver_id} not found")
            driver.pop("assigned_vehicle", None)
            driver["updated_at"] = current_timestamp()
        self._audit("unassign_vehicle", driver_id, {})
        return driver

    def update_license(self, driver_id: str, license_number: str, license_expiry: str, license_class: str = "") -> dict:
        """Update a driver's license information."""
        if len(license_number) > 50:
            raise ValidationError("license_number too long (max 50)")
        if len(license_expiry) > 30:
            raise ValidationError("license_expiry too long (max 30)")
        if len(license_class) > 20:
            raise ValidationError("license_class too long (max 20)")
        from .utils import current_timestamp

        with self._guarded_write("update_license", driver_id) as items:
            driver = next((d for d in items if d["id"] == driver_id), None)
            if not driver:
                raise NotFoundError(f"Driver {driver_id} not found")
            driver["license_number"] = license_number
            driver["license_expiry"] = license_expiry
            if license_class:
                driver["license_class"] = license_class
            driver["updated_at"] = current_timestamp()
        self._audit(
            "update_license",
            driver_id,
            {
                "license_number": license_number,
                "license_expiry": license_expiry,
            },
        )
        return driver

    def get_drivers_by_license_class(self, license_class: str) -> list[dict]:
        """Get drivers filtered by license class."""
        items = self.list_unbound()
        return [d for d in items if d.get("license_class") == license_class]

    def get_drivers_with_expiring_licenses(self, days: int = 30) -> list[dict]:
        """Get drivers whose licenses expire within the given number of days."""
        from datetime import datetime, timedelta, timezone

        cutoff = (datetime.now(timezone.utc) + timedelta(days=days)).isoformat()
        items = self.list_unbound()
        return [d for d in items if d.get("license_expiry", "") and d["license_expiry"] <= cutoff]

    def get_driver_summary(self) -> dict:
        """Get summary statistics for all drivers."""
        items = self.list_unbound()
        active = [d for d in items if not d.get("suspended", False)]
        suspended = [d for d in items if d.get("suspended", False)]
        assigned = [d for d in active if d.get("assigned_vehicle")]
        return {
            "total_drivers": len(items),
            "active_drivers": len(active),
            "suspended_drivers": len(suspended),
            "assigned_drivers": len(assigned),
            "unassigned_drivers": len(active) - len(assigned),
        }

    def search_drivers(self, query: str) -> list[dict]:
        """Search drivers by name, license number, or phone."""
        if len(query) > 200:
            raise ValidationError("query too long (max 200)")
        items = self.list_unbound()
        q = query.lower()
        return [
            d
            for d in items
            if q in str(d.get("name", "")).lower()
            or q in str(d.get("license_number", "")).lower()
            or q in str(d.get("phone", "")).lower()
        ]

    def record_incident(self, driver_id: str, incident_type: str, description: str = "") -> dict:
        """Record a safety incident for a driver."""
        if len(incident_type) > 100:
            raise ValidationError("incident_type too long (max 100)")
        if len(description) > 500:
            raise ValidationError("description too long (max 500)")
        from .utils import current_timestamp

        with self._guarded_write("record_incident", driver_id) as items:
            driver = next((d for d in items if d["id"] == driver_id), None)
            if not driver:
                raise NotFoundError(f"Driver {driver_id} not found")
            incidents = driver.get("incidents", [])
            incidents.append(
                {
                    "type": incident_type,
                    "description": description,
                    "recorded_at": current_timestamp(),
                }
            )
            driver["incidents"] = incidents
            driver["updated_at"] = current_timestamp()
        self._audit("record_incident", driver_id, {"incident_type": incident_type})
        return driver
