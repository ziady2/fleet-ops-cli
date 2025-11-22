"""Manager for fuel records operations."""

from .base_manager import BaseManager
from .constants import SUPPORTED_FUEL_TYPES
from .exceptions import NotFoundError, ValidationError


class FuelManagementManager(BaseManager):
    """Manage fuel records."""

    COLLECTION_NAME = "fuel_records"

    def _validate_data(self, data: dict) -> None:
        """Validate input data before creation."""
        required = {"cost", "fuel_type", "quantity_liters", "vehicle_id"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("station", "")) > 200:
            raise ValidationError("station too long (max 200)")
        if len(data.get("receipt_number", "")) > 100:
            raise ValidationError("receipt_number too long (max 100)")
        if len(data.get("fuel_type", "")) > 50:
            raise ValidationError("fuel_type too long (max 50)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")
        if len(data.get("currency", "")) > 10:
            raise ValidationError("currency too long (max 10)")

    def _allowed_fields(self) -> set[str]:
        """Return fields allowed in update()."""
        return {
            "cost",
            "currency",
            "driver_id",
            "fuel_type",
            "notes",
            "odometer_reading",
            "price_per_liter",
            "quantity_liters",
            "receipt_number",
            "station",
            "tags",
            "vehicle_id",
        }

    def get_by_vehicle(self, vehicle_id: str) -> list[dict]:
        """Get records by vehicle_id."""
        items = self.list_unbound()
        return [i for i in items if i.get("vehicle_id") == vehicle_id]

    def get_by_fuel_type(self, fuel_type: str, strict: bool = False) -> list[dict]:
        """Get fuel records by fuel type."""
        if strict and fuel_type not in SUPPORTED_FUEL_TYPES:
            raise ValidationError(f"Unknown fuel_type: {fuel_type}. Valid: {SUPPORTED_FUEL_TYPES}")
        items = self.list_unbound()
        return [r for r in items if r.get("fuel_type") == fuel_type]

    def get_total_cost(self, vehicle_id: str) -> float:
        """Get total fuel cost for a vehicle."""
        items = self.list_unbound()
        return sum(r.get("cost", 0) for r in items if r.get("vehicle_id") == vehicle_id)

    def add_receipt(self, record_id: str, receipt_number: str) -> dict:
        """Add a receipt number to a fuel record."""
        from .utils import current_timestamp

        with self._guarded_write("add_receipt", record_id) as items:
            record = next((r for r in items if r["id"] == record_id), None)
            if not record:
                raise NotFoundError(f"Record {record_id} not found")
            record["receipt_number"] = receipt_number
            record["updated_at"] = current_timestamp()
        self._audit("add_receipt", record_id, {"receipt_number": receipt_number})
        return record
