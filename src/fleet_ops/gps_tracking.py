"""Manager for gps records operations."""

from .base_manager import BaseManager
from .exceptions import ValidationError


class GpsTrackingManager(BaseManager):
    """Manage gps records."""

    COLLECTION_NAME = "gps_records"

    def _validate_data(self, data: dict) -> None:
        """Validate input data before creation."""
        required = {"latitude", "longitude", "timestamp", "vehicle_id"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("event_type", "")) > 50:
            raise ValidationError("event_type too long (max 50)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")
        if len(data.get("geofence_id", "")) > 100:
            raise ValidationError("geofence_id too long (max 100)")

    def _allowed_fields(self) -> set:
        """Return fields allowed in update()."""
        return {
            "accuracy",
            "altitude",
            "event_type",
            "geofence_id",
            "heading",
            "latitude",
            "longitude",
            "notes",
            "speed_kmh",
            "tags",
            "timestamp",
            "vehicle_id",
        }

    def get_by_vehicle(self, vehicle_id: str) -> list:
        """Get records by vehicle_id."""
        items = self.list_unbound()
        return [i for i in items if i.get("vehicle_id") == vehicle_id]

    def get_latest_position(self, vehicle_id: str) -> dict | None:
        """Get the latest GPS position for a vehicle."""
        items = self.list_unbound()
        vehicle_records = [
            r for r in items if r.get("vehicle_id") == vehicle_id
        ]
        if not vehicle_records:
            return None
        return max(vehicle_records, key=lambda r: r.get("timestamp", ""))

    def get_in_geofence(self, geofence_id: str) -> list:
        """Get GPS records within a geofence."""
        items = self.list_unbound()
        return [r for r in items if r.get("geofence_id") == geofence_id]

