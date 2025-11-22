"""Manager for permits operations."""

from .base_manager import BaseManager
from .constants import PERMIT_TYPES
from .exceptions import NotFoundError, ValidationError


class PermitManagementManager(BaseManager):
    """Manage permits."""

    COLLECTION_NAME = "permits"

    def _validate_data(self, data: dict) -> None:
        """Validate input data before creation."""
        required = {"issue_date", "permit_number", "permit_type", "vehicle_id"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("permit_type", "")) > 100:
            raise ValidationError("permit_type too long (max 100)")
        if len(data.get("permit_number", "")) > 100:
            raise ValidationError("permit_number too long (max 100)")
        if len(data.get("issuing_authority", "")) > 200:
            raise ValidationError("issuing_authority too long (max 200)")
        if len(data.get("jurisdiction", "")) > 100:
            raise ValidationError("jurisdiction too long (max 100)")
        if len(data.get("conditions", "")) > 500:
            raise ValidationError("conditions too long (max 500)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        """Return fields allowed in update()."""
        return {
            "conditions",
            "expiry_date",
            "fee_paid",
            "issue_date",
            "issuing_authority",
            "jurisdiction",
            "notes",
            "permit_number",
            "permit_type",
            "renewal_date",
            "tags",
            "vehicle_id",
        }

    def renew_permit(self, permit_id: str, new_expiry: str) -> dict:
        """Renew a permit."""
        from .utils import current_timestamp

        with self._guarded_write("renew_permit", permit_id) as items:
            permit = next((r for r in items if r["id"] == permit_id), None)
            if not permit:
                raise NotFoundError(f"Permit {permit_id} not found")
            permit["expiry_date"] = new_expiry
            permit["updated_at"] = current_timestamp()
        self._audit(
            "renew_permit",
            permit_id,
            {"new_expiry": new_expiry},
        )
        return permit

    def get_by_vehicle(self, vehicle_id: str) -> list[dict]:
        """Get records by vehicle_id."""
        items = self.list_unbound()
        return [i for i in items if i.get("vehicle_id") == vehicle_id]

    def get_by_permit_type(self, permit_type: str, strict: bool = False) -> list[dict]:
        """Get permits filtered by type."""
        if strict and permit_type not in PERMIT_TYPES:
            raise ValidationError(f"Unknown permit_type: {permit_type}. Valid: {PERMIT_TYPES}")
        items = self.list_unbound()
        return [p for p in items if p.get("permit_type") == permit_type]

    def get_expiring_soon(self, days: int = 30) -> list[dict]:
        """Get records expiring within the given number of days."""
        from datetime import datetime, timedelta, timezone

        cutoff = (datetime.now(timezone.utc) + timedelta(days=days)).isoformat()
        items = self.list_unbound()
        return [r for r in items if r.get("expiry_date", "") <= cutoff and r.get("expiry_date", "") > ""]
