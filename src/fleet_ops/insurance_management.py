"""Manager for insurance policies operations."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .validators import sanitize_text


class InsuranceManagementManager(BaseManager):
    """Manage insurance policies."""

    COLLECTION_NAME = "insurance_policies"

    def _validate_data(self, data: dict) -> None:
        """Validate input data before creation."""
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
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

    def _allowed_fields(self) -> set[str]:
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

    def get_by_vehicle(self, vehicle_id: str) -> list[dict]:
        """Get records by vehicle_id."""
        items = self.list_unbound()
        return [i for i in items if i.get("vehicle_id") == vehicle_id]

    def get_expiring_soon(self, days: int = 30) -> list[dict]:
        """Get records expiring within the given number of days."""
        from datetime import datetime, timedelta, timezone

        cutoff = (datetime.now(timezone.utc) + timedelta(days=days)).isoformat()
        items = self.list_unbound()
        return [r for r in items if r.get("expiry_date", "") <= cutoff and r.get("expiry_date", "") > ""]

    def archive_record(self, record_id: str, reason: str = "") -> dict:
        """Archive a record by marking it as archived."""
        if len(reason) > 500:
            raise ValidationError("reason too long (max 500)")
        from .utils import current_timestamp

        with self._guarded_write("archive", record_id) as items:
            record = next((r for r in items if r["id"] == record_id), None)
            if not record:
                raise NotFoundError(f"Record {record_id} not found")
            record["archived"] = True
            record["archived_at"] = current_timestamp()
            record["archive_reason"] = reason
            record["updated_at"] = current_timestamp()
        self._audit("archive", record_id, {"reason": reason})
        return record

    def restore_record(self, record_id: str) -> dict:
        """Restore a previously archived record."""
        from .utils import current_timestamp

        with self._guarded_write("restore", record_id) as items:
            record = next((r for r in items if r["id"] == record_id), None)
            if not record:
                raise NotFoundError(f"Record {record_id} not found")
            if not record.get("archived"):
                raise ValidationError(f"Record {record_id} is not archived")
            record["archived"] = False
            record.pop("archived_at", None)
            record.pop("archive_reason", None)
            record["updated_at"] = current_timestamp()
        self._audit("restore", record_id, {})
        return record

    def get_active_records(self) -> list[dict]:
        """Get all non-archived records."""
        items = self.list_unbound()
        return [r for r in items if not r.get("archived", False)]

    def get_archived_records(self) -> list[dict]:
        """Get all archived records."""
        items = self.list_unbound()
        return [r for r in items if r.get("archived", False)]

    def get_summary(self) -> dict:
        """Get summary statistics for all records."""
        items = self.list_unbound()
        active = [r for r in items if not r.get("archived", False)]
        archived = [r for r in items if r.get("archived", False)]
        all_tags: dict[str, int] = {}
        for item in items:
            for tag in item.get("tags", []):
                all_tags[tag] = all_tags.get(tag, 0) + 1
        return {
            "total_records": len(items),
            "active_records": len(active),
            "archived_records": len(archived),
            "top_tags": dict(sorted(all_tags.items(), key=lambda x: x[1], reverse=True)[:10]),
        }

    def bulk_archive(self, record_ids: list[str], reason: str = "") -> dict:
        """Archive multiple records at once."""
        if len(reason) > 500:
            raise ValidationError("reason too long (max 500)")
        archived: list[str] = []
        errors: list[dict] = []
        for rid in record_ids:
            try:
                self.archive_record(rid, reason)
                archived.append(rid)
            except (NotFoundError, ValidationError) as exc:
                errors.append({"id": rid, "error": str(exc)})
        return {"archived": archived, "errors": errors}

    def get_by_priority(self, priority: str) -> list[dict]:
        """Get records filtered by priority level."""
        items = self.list_unbound()
        return [r for r in items if r.get("priority") == priority]

    def get_high_priority(self) -> list[dict]:
        """Get records with high or critical priority."""
        items = self.list_unbound()
        return [r for r in items if r.get("priority") in ("high", "critical")]

    def count_by_field(self, field: str) -> dict[str, int]:
        """Count records grouped by a field value."""
        items = self.list_unbound()
        counts: dict[str, int] = {}
        for item in items:
            val = str(item.get(field, "unknown"))
            counts[val] = counts.get(val, 0) + 1
        return counts

    def get_recent(self, limit: int = 20) -> list[dict]:
        """Get the most recently created records."""
        items = self.list_unbound()
        sorted_items = sorted(items, key=lambda x: x.get("created_at", ""), reverse=True)
        return sorted_items[:limit]

    def get_modified_since(self, since_date: str) -> list[dict]:
        """Get records modified after the given date."""
        items = self.list_unbound()
        return [r for r in items if r.get("updated_at", "") >= since_date]

    def calculate_premium(self, policy_id: str, base_rate: float = 5000.0) -> dict:
        """Calculate insurance premium based on risk factors."""
        if base_rate <= 0:
            raise ValidationError("Base rate must be positive")
        records = self.list_unbound()
        policy = next((p for p in records if p["id"] == policy_id), None)
        if not policy:
            raise NotFoundError(f"Policy {policy_id} not found")
        claims_count = policy.get("claims_count", 0)
        vehicle_age = policy.get("vehicle_age_years", 0)
        driver_experience = policy.get("driver_experience_years", 0)
        claims_factor = 1.0 + claims_count * 0.15
        age_factor = 1.0 + max(0, vehicle_age - 5) * 0.03
        experience_discount = max(0.8, 1.0 - driver_experience * 0.02)
        premium = base_rate * claims_factor * age_factor * experience_discount
        return {
            "policy_id": policy_id,
            "base_rate": base_rate,
            "claims_factor": round(claims_factor, 3),
            "age_factor": round(age_factor, 3),
            "experience_discount": round(experience_discount, 3),
            "calculated_premium": round(premium, 2),
            "monthly_payment": round(premium / 12, 2),
        }

    def claims_loss_ratio(self) -> dict:
        """Calculate claims loss ratio across all policies."""
        records = self.list_unbound()
        total_premiums = sum(r.get("premium", 0) for r in records)
        total_claims_paid = sum(r.get("claims_paid", 0) for r in records)
        loss_ratio = total_claims_paid / max(total_premiums, 1) * 100
        return {
            "total_policies": len(records),
            "total_premiums": round(total_premiums, 2),
            "total_claims_paid": round(total_claims_paid, 2),
            "loss_ratio_pct": round(loss_ratio, 1),
            "profitable": loss_ratio < 70,
            "assessment": (
                "excellent"
                if loss_ratio < 40
                else "good" if loss_ratio < 60 else "acceptable" if loss_ratio < 80 else "poor"
            ),
        }

    def coverage_gap_analysis(self, policy_id: str, required_coverages: list[str]) -> dict:
        """Identify gaps in insurance coverage."""
        records = self.list_unbound()
        policy = next((p for p in records if p["id"] == policy_id), None)
        if not policy:
            raise NotFoundError(f"Policy {policy_id} not found")
        current = set(policy.get("coverages", []))
        required = set(required_coverages)
        gaps = required - current
        excess = current - required
        return {
            "policy_id": policy_id,
            "required_coverages": len(required),
            "current_coverages": len(current),
            "gaps": sorted(gaps),
            "excess_coverages": sorted(excess),
            "fully_covered": len(gaps) == 0,
        }
