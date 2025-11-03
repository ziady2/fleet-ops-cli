"""Fleet domain module: FleetOdometerVerificationManager."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetOdometerVerificationManager(BaseManager):
    """Manager for fleet odometer verification operations."""

    COLLECTION_NAME = "fleet_odometer_verification"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"reported_reading", "technician_id", "vehicle_id", "verification_method"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("vehicle_id", "")) > 50:
            raise ValidationError("vehicle_id too long (max 50)")
        if len(data.get("verification_method", "")) > 50:
            raise ValidationError("verification_method too long (max 50)")
        if len(data.get("technician_id", "")) > 50:
            raise ValidationError("technician_id too long (max 50)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        return {
            "discrepancy_km",
            "engine_hours",
            "gps_distance_km",
            "notes",
            "previous_reading",
            "reported_reading",
            "tags",
            "tamper_detected",
            "technician_id",
            "vehicle_id",
            "verification_date",
            "verification_method",
            "verified_reading",
        }

    def confirm_verification(self, verification_id: str, verified_reading: float) -> dict:
        if verified_reading < 0:
            raise ValidationError("Verified reading cannot be negative")
        with self._guarded_write("confirm_verification", verification_id) as items:
            item = next((i for i in items if i["id"] == verification_id), None)
            if not item:
                raise NotFoundError(f"FleetOdometerVerificationManager item {verification_id} not found")
            item["verified_reading"] = verified_reading
            reported = item.get("reported_reading", 0)
            if isinstance(reported, (int, float)):
                item["discrepancy_km"] = abs(verified_reading - reported)
            item["verified_at"] = current_timestamp()
            item["updated_at"] = current_timestamp()
        self._audit("confirm_verification", verification_id, {"verified_reading": verified_reading})
        return item

    def get_verifications_by_vehicle(self, vehicle_id: str) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if i.get("vehicle_id") == vehicle_id]

    def get_tamper_alerts(self) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if i.get("tamper_detected")]

    def get_high_discrepancy_records(self, threshold_km: float = 100.0) -> list[dict]:
        items = self.list_unbound()
        return [
            i for i in items if isinstance(i.get("discrepancy_km"), (int, float)) and i["discrepancy_km"] > threshold_km
        ]

    def calculate_avg_discrepancy(self) -> float:
        items = self.list_unbound()
        vals = [i["discrepancy_km"] for i in items if isinstance(i.get("discrepancy_km"), (int, float))]
        if not vals:
            return 0.0
        return sum(vals) / len(vals)
