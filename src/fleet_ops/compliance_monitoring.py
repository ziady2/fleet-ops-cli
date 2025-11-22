"""Manager for compliance records operations."""

from .base_manager import BaseManager
from .constants import COMPLIANCE_STATUSES
from .exceptions import NotFoundError, ValidationError


class ComplianceMonitoringManager(BaseManager):
    """Manage compliance records."""

    COLLECTION_NAME = "compliance_records"

    def _validate_data(self, data: dict) -> None:
        """Validate input data before creation."""
        required = {
            "compliance_status",
            "entity_id",
            "entity_type",
            "regulation",
        }
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("regulation", "")) > 200:
            raise ValidationError("regulation too long (max 200)")
        if len(data.get("entity_type", "")) > 50:
            raise ValidationError("entity_type too long (max 50)")
        if len(data.get("inspector", "")) > 200:
            raise ValidationError("inspector too long (max 200)")
        if len(data.get("findings", "")) > 500:
            raise ValidationError("findings too long (max 500)")
        if len(data.get("corrective_actions", "")) > 500:
            raise ValidationError("corrective_actions too long (max 500)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        """Return fields allowed in update()."""
        return {
            "compliance_status",
            "corrective_actions",
            "entity_id",
            "entity_type",
            "expiry_date",
            "findings",
            "inspector",
            "last_audit_date",
            "notes",
            "penalty_amount",
            "regulation",
            "tags",
        }

    def update_status(self, record_id: str, new_status: str) -> dict:
        """Update the compliance status of a record."""
        if new_status not in COMPLIANCE_STATUSES:
            raise ValidationError(f"Invalid compliance status: {new_status}. Valid: {COMPLIANCE_STATUSES}")
        from .utils import current_timestamp

        with self._guarded_write("update_status", record_id) as items:
            record = next((r for r in items if r["id"] == record_id), None)
            if not record:
                raise NotFoundError(f"Record {record_id} not found")
            record["compliance_status"] = new_status
            record["updated_at"] = current_timestamp()
        self._audit("update_status", record_id, {"new_status": new_status})
        return record

    def get_by_entity(self, entity_id: str) -> list[dict]:
        """Get records by entity_id."""
        items = self.list_unbound()
        return [i for i in items if i.get("entity_id") == entity_id]

    def get_expiring_soon(self, days: int = 30) -> list[dict]:
        """Get records expiring within the given number of days."""
        from datetime import datetime, timedelta, timezone

        cutoff = (datetime.now(timezone.utc) + timedelta(days=days)).isoformat()
        items = self.list_unbound()
        return [r for r in items if r.get("expiry_date", "") <= cutoff and r.get("expiry_date", "") > ""]
