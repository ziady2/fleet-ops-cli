"""Manager for training records operations."""

from .base_manager import BaseManager
from .constants import TRAINING_TYPES
from .exceptions import NotFoundError, ValidationError
from .validators import sanitize_text


class TrainingRecordsManager(BaseManager):
    """Manage training records."""

    COLLECTION_NAME = "training_records"

    def _validate_data(self, data: dict) -> None:
        """Validate input data before creation."""
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"driver_id", "trainer", "training_date", "training_type"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("training_type", "")) > 100:
            raise ValidationError("training_type too long (max 100)")
        if len(data.get("trainer", "")) > 200:
            raise ValidationError("trainer too long (max 200)")
        if len(data.get("certificate_number", "")) > 100:
            raise ValidationError("certificate_number too long (max 100)")
        if len(data.get("training_provider", "")) > 200:
            raise ValidationError("training_provider too long (max 200)")
        if len(data.get("location", "")) > 200:
            raise ValidationError("location too long (max 200)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        """Return fields allowed in update()."""
        return {
            "certificate_number",
            "driver_id",
            "duration_hours",
            "expiry_date",
            "location",
            "notes",
            "passed",
            "score",
            "tags",
            "trainer",
            "training_date",
            "training_provider",
            "training_type",
        }

    def get_by_driver(self, driver_id: str) -> list[dict]:
        """Get records by driver_id."""
        items = self.list_unbound()
        return [i for i in items if i.get("driver_id") == driver_id]

    def get_by_training_type(self, training_type: str, strict: bool = False) -> list[dict]:
        """Get records filtered by training type."""
        if strict and training_type not in TRAINING_TYPES:
            raise ValidationError(f"Unknown training_type: {training_type}. Valid: {TRAINING_TYPES}")
        items = self.list_unbound()
        return [r for r in items if r.get("training_type") == training_type]

    def get_expiring_certifications(self, days: int = 30) -> list[dict]:
        """Get training certifications expiring soon."""
        from datetime import datetime, timedelta, timezone

        cutoff = (datetime.now(timezone.utc) + timedelta(days=days)).isoformat()
        items = self.list_unbound()
        return [r for r in items if r.get("expiry_date", "") <= cutoff and r.get("expiry_date", "") > ""]

    def record_completion(self, record_id: str, score: float) -> dict:
        """Record training completion with score."""
        if score < 0 or score > 100:
            raise ValidationError("Score must be between 0 and 100")
        from .utils import current_timestamp

        with self._guarded_write("record_completion", record_id) as items:
            record = next((r for r in items if r["id"] == record_id), None)
            if not record:
                raise NotFoundError(f"Record {record_id} not found")
            record["score"] = score
            record["passed"] = score >= 70
            record["updated_at"] = current_timestamp()
        self._audit(
            "record_completion",
            record_id,
            {"score": score},
        )
        return record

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

    def certification_matrix(self) -> dict:
        """Generate a certification compliance matrix across all drivers."""
        records = self.list_unbound()
        driver_certs: dict[str, set] = {}
        all_cert_types: set[str] = set()
        for r in records:
            did = r.get("driver_id", "")
            cert = r.get("certification_type", "")
            if did and cert:
                driver_certs.setdefault(did, set()).add(cert)
                all_cert_types.add(cert)
        fully_certified = sum(1 for certs in driver_certs.values() if certs >= all_cert_types)
        return {
            "total_drivers": len(driver_certs),
            "total_cert_types": len(all_cert_types),
            "fully_certified_drivers": fully_certified,
            "certification_types": sorted(all_cert_types),
            "avg_certs_per_driver": round(sum(len(c) for c in driver_certs.values()) / max(len(driver_certs), 1), 1),
            "coverage_pct": round(fully_certified / max(len(driver_certs), 1) * 100, 1),
        }

    def training_hours_analysis(self) -> dict:
        """Analyze training hours across the organization."""
        records = self.list_unbound()
        total_hours = sum(r.get("duration_hours", 0) for r in records)
        by_type: dict[str, float] = {}
        for r in records:
            tt = r.get("training_type", "general")
            by_type[tt] = by_type.get(tt, 0) + r.get("duration_hours", 0)
        completed = sum(1 for r in records if r.get("completed"))
        pass_rate = sum(1 for r in records if r.get("passed")) / max(len(records), 1) * 100
        return {
            "total_records": len(records),
            "total_hours": round(total_hours, 1),
            "completed": completed,
            "completion_rate": round(completed / max(len(records), 1) * 100, 1),
            "pass_rate": round(pass_rate, 1),
            "hours_by_type": {k: round(v, 1) for k, v in sorted(by_type.items(), key=lambda x: x[1], reverse=True)},
            "avg_hours_per_training": round(total_hours / max(len(records), 1), 1),
        }

    def expiring_certifications(self, days_ahead: int = 60) -> list[dict]:
        """Find certifications expiring within N days."""
        if days_ahead < 0:
            raise ValidationError("days_ahead cannot be negative")
        from datetime import datetime, timedelta

        cutoff = (datetime.utcnow() + timedelta(days=days_ahead)).isoformat()
        now = datetime.utcnow().isoformat()
        records = self.list_unbound()
        expiring = []
        for r in records:
            exp = r.get("expiry_date", "")
            if exp and exp <= cutoff and r.get("passed"):
                expired = exp < now
                try:
                    days_left = max(0, (datetime.fromisoformat(exp.replace("Z", "+00:00")) - datetime.utcnow()).days)
                except (ValueError, AttributeError):
                    days_left = 0
                expiring.append(
                    {
                        "record_id": r["id"],
                        "driver_id": r.get("driver_id", ""),
                        "certification": r.get("certification_type", ""),
                        "expiry_date": exp,
                        "days_left": days_left,
                        "expired": expired,
                    }
                )
        return sorted(expiring, key=lambda x: x["days_left"])
