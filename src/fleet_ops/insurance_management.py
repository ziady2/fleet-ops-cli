"""Manager for insurance policies operations."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError


class InsuranceManagementManager(BaseManager):
    """Manage insurance policies."""

    COLLECTION_NAME = "insurance_policies"

    def _validate_data(self, data: dict) -> None:
        """Validate input data before creation."""
        required = {"coverage_type", "policy_number", "provider", "vehicle_id"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("provider", "")) > 200:
            raise ValidationError("provider too long (max 200)")
        if len(data.get("policy_number", "")) > 100:
            raise ValidationError("policy_number too long (max 100)")
        if len(data.get("coverage_type", "")) > 100:
            raise ValidationError("coverage_type too long (max 100)")
        if len(data.get("agent_name", "")) > 200:
            raise ValidationError("agent_name too long (max 200)")
        if len(data.get("agent_phone", "")) > 20:
            raise ValidationError("agent_phone too long (max 20)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set:
        """Return fields allowed in update()."""
        return {
            "agent_name",
            "agent_phone",
            "coverage_amount",
            "coverage_type",
            "deductible",
            "end_date",
            "notes",
            "policy_number",
            "premium",
            "provider",
            "start_date",
            "tags",
            "vehicle_id",
        }

    def renew_policy(self, policy_id: str, new_expiry: str) -> dict:
        """Renew a policy."""
        from .utils import current_timestamp

        with self._guarded_write("renew_policy", policy_id) as items:
            policy = next((r for r in items if r["id"] == policy_id), None)
            if not policy:
                raise NotFoundError(f"Policy {policy_id} not found")
            policy["end_date"] = new_expiry
            policy["updated_at"] = current_timestamp()
        self._audit(
            "renew_policy",
            policy_id,
            {"new_expiry": new_expiry},
        )
        return policy

    def get_by_vehicle(self, vehicle_id: str) -> list:
        """Get records by vehicle_id."""
        items = self.list_unbound()
        return [i for i in items if i.get("vehicle_id") == vehicle_id]

    def get_expiring_soon(self, days: int = 30) -> list:
        """Get records expiring within the given number of days."""
        from datetime import datetime, timedelta, timezone

        cutoff = (
            datetime.now(timezone.utc) + timedelta(days=days)
        ).isoformat()
        items = self.list_unbound()
        return [
            r
            for r in items
            if r.get("expiry_date", "") <= cutoff
            and r.get("expiry_date", "") > ""
        ]

