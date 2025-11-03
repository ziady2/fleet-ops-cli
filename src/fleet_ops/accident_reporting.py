"""Manager for accident reports operations."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .validators import sanitize_text


class AccidentReportingManager(BaseManager):
    """Manage accident reports."""

    COLLECTION_NAME = "accident_reports"

    def _validate_data(self, data: dict) -> None:
        """Validate input data before creation."""
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"date", "location", "report_number", "vehicle_id"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("report_number", "")) > 100:
            raise ValidationError("report_number too long (max 100)")
        if len(data.get("location", "")) > 200:
            raise ValidationError("location too long (max 200)")
        if len(data.get("description", "")) > 500:
            raise ValidationError("description too long (max 500)")
        if len(data.get("severity", "")) > 50:
            raise ValidationError("severity too long (max 50)")
        if len(data.get("police_report_number", "")) > 100:
            raise ValidationError("police_report_number too long (max 100)")
        if len(data.get("insurance_claim_number", "")) > 100:
            raise ValidationError("insurance_claim_number too long (max 100)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        """Return fields allowed in update()."""
        return {
            "date",
            "description",
            "driver_id",
            "fatalities_count",
            "injuries_count",
            "insurance_claim_number",
            "location",
            "notes",
            "police_report_number",
            "property_damage_estimate",
            "report_number",
            "severity",
            "tags",
            "vehicle_id",
            "witnesses",
        }

    def add_witness(self, report_id: str, witness_info: str) -> dict:
        """Add a witness to an accident report."""
        from .utils import current_timestamp

        with self._guarded_write("add_witness", report_id) as items:
            report = next((r for r in items if r["id"] == report_id), None)
            if not report:
                raise NotFoundError(f"Report {report_id} not found")
            witnesses = report.get("witnesses", [])
            if not isinstance(witnesses, list):
                witnesses = []
            witnesses.append(witness_info)
            report["witnesses"] = witnesses
            report["updated_at"] = current_timestamp()
        self._audit(
            "add_witness",
            report_id,
            {"witness_info": witness_info},
        )
        return report

    def get_by_vehicle(self, vehicle_id: str) -> list[dict]:
        """Get records by vehicle_id."""
        items = self.list_unbound()
        return [i for i in items if i.get("vehicle_id") == vehicle_id]

    def get_by_severity(self, severity: str) -> list[dict]:
        """Get records by severity."""
        items = self.list_unbound()
        return [i for i in items if i.get("severity") == severity]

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

    def incident_severity_analysis(self) -> dict:
        """Analyze incident severity distribution and costs."""
        records = self.list_unbound()
        severity_costs: dict[str, dict] = {}
        for r in records:
            sev = r.get("severity", "minor")
            if sev not in severity_costs:
                severity_costs[sev] = {"count": 0, "total_cost": 0.0, "injuries": 0}
            severity_costs[sev]["count"] += 1
            severity_costs[sev]["total_cost"] += r.get("damage_cost", 0)
            severity_costs[sev]["injuries"] += r.get("injury_count", 0)
        total_cost = sum(d["total_cost"] for d in severity_costs.values())
        total_incidents = sum(d["count"] for d in severity_costs.values())
        return {
            "total_incidents": total_incidents,
            "total_cost": round(total_cost, 2),
            "avg_cost_per_incident": round(total_cost / max(total_incidents, 1), 2),
            "by_severity": {
                k: {"count": v["count"], "cost": round(v["total_cost"], 2), "injuries": v["injuries"]}
                for k, v in severity_costs.items()
            },
            "total_injuries": sum(d["injuries"] for d in severity_costs.values()),
        }

    def driver_incident_rate(self) -> dict:
        """Calculate incident rates per driver."""
        records = self.list_unbound()
        driver_incidents: dict[str, int] = {}
        for r in records:
            did = r.get("driver_id", "")
            driver_incidents[did] = driver_incidents.get(did, 0) + 1
        counts = list(driver_incidents.values())
        avg = sum(counts) / max(len(counts), 1) if counts else 0
        repeat_offenders = {k: v for k, v in driver_incidents.items() if v >= 3}
        return {
            "total_drivers_involved": len(driver_incidents),
            "total_incidents": len(records),
            "avg_per_driver": round(avg, 2),
            "max_per_driver": max(counts) if counts else 0,
            "repeat_offenders": len(repeat_offenders),
            "repeat_offender_pct": round(len(repeat_offenders) / max(len(driver_incidents), 1) * 100, 1),
        }

    def calculate_insurance_impact(self, incident_id: str, base_premium: float = 5000.0) -> dict:
        """Estimate impact of an incident on insurance premiums."""
        if base_premium <= 0:
            raise ValidationError("Base premium must be positive")
        records = self.list_unbound()
        incident = next((r for r in records if r["id"] == incident_id), None)
        if not incident:
            raise NotFoundError(f"Incident {incident_id} not found")
        severity_multipliers = {"minor": 1.05, "moderate": 1.15, "major": 1.30, "critical": 1.50}
        severity = incident.get("severity", "minor")
        multiplier = severity_multipliers.get(severity, 1.05)
        at_fault = incident.get("at_fault", False)
        if at_fault:
            multiplier *= 1.2
        new_premium = base_premium * multiplier
        increase = new_premium - base_premium
        return {
            "incident_id": incident_id,
            "severity": severity,
            "at_fault": at_fault,
            "base_premium": round(base_premium, 2),
            "estimated_new_premium": round(new_premium, 2),
            "annual_increase": round(increase, 2),
            "increase_pct": round((multiplier - 1) * 100, 1),
            "surcharge_duration_years": 3 if at_fault else 1,
        }
