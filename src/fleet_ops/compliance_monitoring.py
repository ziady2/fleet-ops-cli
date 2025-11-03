"""Manager for compliance records operations."""

from .base_manager import BaseManager
from .constants import COMPLIANCE_STATUSES
from .exceptions import NotFoundError, ValidationError
from .validators import sanitize_text


class ComplianceMonitoringManager(BaseManager):
    """Manage compliance records."""

    COLLECTION_NAME = "compliance_records"

    def _validate_data(self, data: dict) -> None:
        """Validate input data before creation."""
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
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

    def violation_severity_score(self, entity_id: str) -> dict:
        """Calculate a weighted severity score for all violations of an entity."""
        records = self.list_unbound()
        entity_records = [r for r in records if r.get("entity_id") == entity_id]
        severity_weights = {"critical": 10, "major": 5, "minor": 2, "warning": 1}
        total_score = 0
        violation_counts: dict[str, int] = {}
        for r in entity_records:
            severity = r.get("severity", "minor")
            weight = severity_weights.get(severity, 1)
            total_score += weight
            violation_counts[severity] = violation_counts.get(severity, 0) + 1
        risk_level = (
            "critical" if total_score > 50 else "high" if total_score > 25 else "medium" if total_score > 10 else "low"
        )
        return {
            "entity_id": entity_id,
            "total_violations": len(entity_records),
            "severity_score": total_score,
            "risk_level": risk_level,
            "breakdown": violation_counts,
        }

    def audit_readiness(self, requirements: list[str], completed: list[str]) -> dict:
        """Calculate audit readiness percentage."""
        if not requirements:
            raise ValidationError("Requirements list cannot be empty")
        completed_set = set(completed)
        met = [r for r in requirements if r in completed_set]
        missing = [r for r in requirements if r not in completed_set]
        pct = len(met) / len(requirements) * 100
        return {
            "total_requirements": len(requirements),
            "completed": len(met),
            "missing": len(missing),
            "readiness_pct": round(pct, 1),
            "missing_items": missing[:10],
            "audit_ready": pct >= 90,
        }

    def regulation_gap_analysis(self, current_policies: list[str], required_policies: list[str]) -> dict:
        """Analyze gaps between current and required regulatory policies."""
        current_set = set(current_policies)
        required_set = set(required_policies)
        gaps = required_set - current_set
        excess = current_set - required_set
        overlap = current_set & required_set
        coverage = len(overlap) / max(len(required_set), 1) * 100
        return {
            "total_required": len(required_set),
            "total_current": len(current_set),
            "gaps": sorted(gaps),
            "excess_policies": sorted(excess),
            "coverage_pct": round(coverage, 1),
            "compliant": len(gaps) == 0,
            "priority_gaps": sorted(gaps)[:5],
        }

    def compliance_trend(self) -> dict:
        """Analyze compliance violation trends over time."""
        records = self.list_unbound()
        monthly: dict[str, int] = {}
        for r in records:
            month = r.get("created_at", "")[:7]
            if month:
                monthly[month] = monthly.get(month, 0) + 1
        sorted_months = sorted(monthly.keys())
        if len(sorted_months) >= 2:
            first = monthly[sorted_months[0]]
            last = monthly[sorted_months[-1]]
            trend = ((last - first) / max(first, 1)) * 100
        else:
            trend = 0.0
        return {
            "total_violations": len(records),
            "months_tracked": len(sorted_months),
            "monthly_data": {m: monthly[m] for m in sorted_months[-12:]},
            "trend_pct": round(trend, 1),
            "direction": "improving" if trend < -10 else "worsening" if trend > 10 else "stable",
        }
