"""Manager for customs records operations."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError


class CustomsClearanceManager(BaseManager):
    """Manage customs records."""

    COLLECTION_NAME = "customs_records"

    def _validate_data(self, data: dict) -> None:
        """Validate input data before creation."""
        required = {
            "cargo_id",
            "declaration_number",
            "destination_country",
            "origin_country",
        }
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("declaration_number", "")) > 100:
            raise ValidationError("declaration_number too long (max 100)")
        if len(data.get("origin_country", "")) > 100:
            raise ValidationError("origin_country too long (max 100)")
        if len(data.get("destination_country", "")) > 100:
            raise ValidationError("destination_country too long (max 100)")
        if len(data.get("customs_broker", "")) > 200:
            raise ValidationError("customs_broker too long (max 200)")
        if len(data.get("hs_code", "")) > 20:
            raise ValidationError("hs_code too long (max 20)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set:
        """Return fields allowed in update()."""
        return {
            "cargo_id",
            "clearance_status",
            "customs_broker",
            "declaration_number",
            "declared_value",
            "destination_country",
            "document_references",
            "duty_amount",
            "hs_code",
            "inspection_required",
            "notes",
            "origin_country",
            "tags",
        }

    def update_clearance_status(self, record_id: str, new_status: str) -> dict:
        """Update the status of a record."""
        from .utils import current_timestamp

        with self._guarded_write(
            "update_clearance_status", record_id
        ) as items:
            record = next((r for r in items if r["id"] == record_id), None)
            if not record:
                raise NotFoundError(f"Record {record_id} not found")
            record["clearance_status"] = new_status
            record["updated_at"] = current_timestamp()
        self._audit(
            "update_clearance_status", record_id, {"new_status": new_status}
        )
        return record

    def get_by_cargo(self, cargo_id: str) -> list:
        """Get records by cargo_id."""
        items = self.list_unbound()
        return [i for i in items if i.get("cargo_id") == cargo_id]

    def get_pending_clearances(self) -> list:
        """Get all pending customs clearances."""
        items = self.list_unbound()
        return [r for r in items if r.get("clearance_status") == "pending"]

