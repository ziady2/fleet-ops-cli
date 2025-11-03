"""Manager for safety records operations."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .validators import sanitize_text


class SafetyManagementManager(BaseManager):
    """Manage safety records."""

    COLLECTION_NAME = "safety_records"

    def _validate_data(self, data: dict) -> None:
        """Validate input data before creation."""
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"date", "incident_type", "location", "severity"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("incident_type", "")) > 100:
            raise ValidationError("incident_type too long (max 100)")
        if len(data.get("location", "")) > 200:
            raise ValidationError("location too long (max 200)")
        if len(data.get("severity", "")) > 50:
            raise ValidationError("severity too long (max 50)")
        if len(data.get("description", "")) > 500:
            raise ValidationError("description too long (max 500)")
        if len(data.get("corrective_action", "")) > 500:
            raise ValidationError("corrective_action too long (max 500)")
        if len(data.get("report_number", "")) > 100:
            raise ValidationError("report_number too long (max 100)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        """Return fields allowed in update()."""
        return {
            "corrective_action",
            "date",
            "description",
            "driver_id",
            "incident_type",
            "injuries",
            "investigation_status",
            "location",
            "notes",
            "property_damage",
            "report_number",
            "severity",
            "tags",
            "vehicle_id",
        }

    def update_investigation(self, record_id: str, investigation_status: str) -> dict:
        """Update the investigation status."""
        from .utils import current_timestamp

        with self._guarded_write("update_investigation", record_id) as items:
            record = next((r for r in items if r["id"] == record_id), None)
            if not record:
                raise NotFoundError(f"Record {record_id} not found")
            record["investigation_status"] = investigation_status
            record["updated_at"] = current_timestamp()
        self._audit(
            "update_investigation",
            record_id,
            {"investigation_status": investigation_status},
        )
        return record

    def get_by_severity(self, severity: str) -> list[dict]:
        """Get records by severity."""
        items = self.list_unbound()
        return [i for i in items if i.get("severity") == severity]

    def get_by_vehicle(self, vehicle_id: str) -> list[dict]:
        """Get records by vehicle_id."""
        items = self.list_unbound()
        return [i for i in items if i.get("vehicle_id") == vehicle_id]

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

    def calculate_safety_score(self, driver_id: str) -> dict:
        """Calculate a composite safety score for a driver (0-100)."""
        records = self.list_unbound()
        driver_records = [r for r in records if r.get("driver_id") == driver_id]
        if not driver_records:
            return {"driver_id": driver_id, "status": "no_data", "score": 0}
        incidents = sum(1 for r in driver_records if r.get("incident"))
        violations = sum(1 for r in driver_records if r.get("violation"))
        near_misses = sum(1 for r in driver_records if r.get("near_miss"))
        total = len(driver_records)
        incident_rate = incidents / max(total, 1) * 100
        violation_rate = violations / max(total, 1) * 100
        base_score: float = 100
        base_score -= incident_rate * 5
        base_score -= violation_rate * 3
        base_score -= near_misses * 2
        score = max(0, min(100, base_score))
        return {
            "driver_id": driver_id,
            "safety_score": round(score, 1),
            "incidents": incidents,
            "violations": violations,
            "near_misses": near_misses,
            "total_records": total,
            "rating": "excellent" if score >= 90 else "good" if score >= 70 else "fair" if score >= 50 else "poor",
        }

    def fleet_safety_dashboard(self) -> dict:
        """Generate fleet-wide safety metrics dashboard."""
        records = self.list_unbound()
        total_incidents = sum(1 for r in records if r.get("incident"))
        total_violations = sum(1 for r in records if r.get("violation"))
        drivers = set(r.get("driver_id") for r in records)
        incident_rate_per_driver = total_incidents / max(len(drivers), 1)
        severity_counts: dict[str, int] = {}
        for r in records:
            sev = r.get("severity", "low")
            severity_counts[sev] = severity_counts.get(sev, 0) + 1
        return {
            "total_records": len(records),
            "total_drivers": len(drivers),
            "total_incidents": total_incidents,
            "total_violations": total_violations,
            "incident_rate_per_driver": round(incident_rate_per_driver, 2),
            "severity_breakdown": severity_counts,
            "fleet_safety_index": round(max(0, 100 - incident_rate_per_driver * 10), 1),
        }

    def risk_assessment(self, driver_id: str) -> dict:
        """Perform a risk assessment for a driver based on recent history."""
        records = self.list_unbound()
        driver_records = [r for r in records if r.get("driver_id") == driver_id]
        recent = driver_records[-20:] if len(driver_records) > 20 else driver_records
        risk_factors = {
            "speeding": sum(1 for r in recent if r.get("speeding")),
            "hard_braking": sum(1 for r in recent if r.get("hard_braking")),
            "fatigue": sum(1 for r in recent if r.get("fatigue_flag")),
            "distraction": sum(1 for r in recent if r.get("distraction")),
        }
        total_risk = sum(risk_factors.values())
        risk_level = (
            "critical" if total_risk > 10 else "high" if total_risk > 5 else "moderate" if total_risk > 2 else "low"
        )
        return {
            "driver_id": driver_id,
            "records_analyzed": len(recent),
            "risk_factors": risk_factors,
            "total_risk_events": total_risk,
            "risk_level": risk_level,
            "recommended_action": (
                "mandatory_retraining"
                if risk_level == "critical"
                else "coaching" if risk_level == "high" else "monitoring" if risk_level == "moderate" else "none"
            ),
        }
