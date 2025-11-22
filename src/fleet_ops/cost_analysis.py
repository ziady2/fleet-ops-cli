"""Manager for cost records operations."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError


class CostAnalysisManager(BaseManager):
    """Manage cost records."""

    COLLECTION_NAME = "cost_records"

    def _validate_data(self, data: dict) -> None:
        """Validate input data before creation."""
        required = {"amount", "category", "date", "description"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("category", "")) > 100:
            raise ValidationError("category too long (max 100)")
        if len(data.get("description", "")) > 500:
            raise ValidationError("description too long (max 500)")
        if len(data.get("receipt_number", "")) > 100:
            raise ValidationError("receipt_number too long (max 100)")
        if len(data.get("vendor", "")) > 200:
            raise ValidationError("vendor too long (max 200)")
        if len(data.get("currency", "")) > 10:
            raise ValidationError("currency too long (max 10)")
        if len(data.get("approved_by", "")) > 200:
            raise ValidationError("approved_by too long (max 200)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        """Return fields allowed in update()."""
        return {
            "amount",
            "approved_by",
            "category",
            "currency",
            "date",
            "description",
            "driver_id",
            "notes",
            "receipt_number",
            "tags",
            "tax_amount",
            "vehicle_id",
            "vendor",
        }

    def get_by_category(self, category: str) -> list[dict]:
        """Get records by category."""
        items = self.list_unbound()
        return [i for i in items if i.get("category") == category]

    def get_by_vehicle(self, vehicle_id: str) -> list[dict]:
        """Get records by vehicle_id."""
        items = self.list_unbound()
        return [i for i in items if i.get("vehicle_id") == vehicle_id]

    def get_total_by_category(self) -> dict:
        """Get total costs grouped by category."""
        items = self.list_unbound()
        totals: dict[str, float] = {}
        for item in items:
            cat = item.get("category", "uncategorized")
            totals[cat] = totals.get(cat, 0) + item.get("amount", 0)
        return totals

    def approve_cost(self, record_id: str, approver: str) -> dict:
        """Approve a cost record."""
        from .utils import current_timestamp

        with self._guarded_write("approve_cost", record_id) as items:
            record = next((r for r in items if r["id"] == record_id), None)
            if not record:
                raise NotFoundError(f"Record {record_id} not found")
            record["approved_by"] = approver
            record["updated_at"] = current_timestamp()
        self._audit("approve_cost", record_id, {"approver": approver})
        return record
