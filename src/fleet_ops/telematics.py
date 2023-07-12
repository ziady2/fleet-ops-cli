"""Manager for telematics data operations."""

from .base_manager import BaseManager
from .exceptions import ValidationError


class TelematicsManager(BaseManager):
    """Manage telematics data."""

    COLLECTION_NAME = "telematics_data"

    def _validate_data(self, data: dict) -> None:
        """Validate input data before creation."""
        required = {"data_type", "device_id", "timestamp", "vehicle_id"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("device_id", "")) > 100:
            raise ValidationError("device_id too long (max 100)")
        if len(data.get("data_type", "")) > 50:
            raise ValidationError("data_type too long (max 50)")
        if len(data.get("diagnostic_codes", "")) > 500:
            raise ValidationError("diagnostic_codes too long (max 500)")
        if len(data.get("firmware_version", "")) > 50:
            raise ValidationError("firmware_version too long (max 50)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set:
        """Return fields allowed in update()."""
        return {
            "battery_voltage",
            "data_type",
            "device_id",
            "diagnostic_codes",
            "engine_rpm",
            "firmware_version",
            "fuel_level",
            "notes",
            "signal_strength",
            "speed_kmh",
            "tags",
            "timestamp",
            "vehicle_id",
        }

    def get_by_vehicle(self, vehicle_id: str) -> list:
        """Get records by vehicle_id."""
        items = self.list_unbound()
        return [i for i in items if i.get("vehicle_id") == vehicle_id]

    def get_by_device(self, device_id: str) -> list:
        """Get records by device_id."""
        items = self.list_unbound()
        return [i for i in items if i.get("device_id") == device_id]

    def get_diagnostics(self, vehicle_id: str) -> list:
        """Get diagnostic records for a vehicle."""
        items = self.list_unbound()
        return [
            t
            for t in items
            if t.get("vehicle_id") == vehicle_id and t.get("diagnostic_codes")
        ]

