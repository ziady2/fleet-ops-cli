"""Manager for analytics reports operations."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .validators import sanitize_text


class AnalyticsDashboardManager(BaseManager):
    """Manage analytics reports."""

    COLLECTION_NAME = "analytics_reports"

    def _validate_data(self, data: dict) -> None:
        """Validate input data before creation."""
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"period_end", "period_start", "report_name", "report_type"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("report_name", "")) > 200:
            raise ValidationError("report_name too long (max 200)")
        if len(data.get("report_type", "")) > 100:
            raise ValidationError("report_type too long (max 100)")
        if len(data.get("summary", "")) > 500:
            raise ValidationError("summary too long (max 500)")
        if len(data.get("generated_by", "")) > 200:
            raise ValidationError("generated_by too long (max 200)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        """Return fields allowed in update()."""
        return {
            "data_sources",
            "filters",
            "generated_by",
            "metrics",
            "notes",
            "period_end",
            "period_start",
            "report_name",
            "report_type",
            "summary",
            "tags",
        }

    def generate_summary(self, report_id: str, summary_text: str) -> dict:
        """Generate a summary for a report."""
        from .utils import current_timestamp

        with self._guarded_write("generate_summary", report_id) as items:
            report = next((r for r in items if r["id"] == report_id), None)
            if not report:
                raise NotFoundError(f"Report {report_id} not found")
            report["summary"] = summary_text
            report["updated_at"] = current_timestamp()
        self._audit(
            "generate_summary",
            report_id,
            {"summary": summary_text},
        )
        return report

    def get_by_type(self, report_type: str) -> list[dict]:
        """Get records by report_type."""
        items = self.list_unbound()
        return [i for i in items if i.get("report_type") == report_type]

    def get_recent_reports(self, limit: int = 10) -> list[dict]:
        """Get the most recent reports."""
        items = self.list_unbound()
        sorted_items = sorted(items, key=lambda r: r.get("created_at", ""), reverse=True)
        return sorted_items[:limit]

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

    def fleet_utilization_rate(self, total_fleet_size: int) -> dict:
        """Calculate fleet utilization rate and efficiency metrics."""
        if total_fleet_size <= 0:
            raise ValidationError("Fleet size must be positive")
        records = self.list_unbound()
        active_vehicles = set(r.get("vehicle_id") for r in records if r.get("active"))
        utilization = len(active_vehicles) / total_fleet_size * 100
        total_revenue = sum(r.get("revenue", 0) for r in records)
        total_cost = sum(r.get("cost", 0) for r in records)
        return {
            "total_fleet_size": total_fleet_size,
            "active_vehicles": len(active_vehicles),
            "utilization_rate": round(utilization, 1),
            "total_revenue": round(total_revenue, 2),
            "total_cost": round(total_cost, 2),
            "profit_margin": round((total_revenue - total_cost) / max(total_revenue, 1) * 100, 1),
            "revenue_per_vehicle": round(total_revenue / max(len(active_vehicles), 1), 2),
        }

    def kpi_scorecard(self) -> dict:
        """Generate a KPI scorecard for fleet operations."""
        records = self.list_unbound()
        total = len(records)
        on_time = sum(1 for r in records if r.get("on_time"))
        safety_incidents = sum(1 for r in records if r.get("safety_incident"))
        fuel_efficiency = sum(r.get("mpg", 0) for r in records) / max(total, 1)
        customer_rating = sum(r.get("customer_rating", 0) for r in records if r.get("customer_rating"))
        rated_count = sum(1 for r in records if r.get("customer_rating"))
        return {
            "total_operations": total,
            "on_time_delivery_pct": round(on_time / max(total, 1) * 100, 1),
            "safety_incident_rate": round(safety_incidents / max(total, 1) * 1000, 2),
            "avg_fuel_efficiency": round(fuel_efficiency, 2),
            "avg_customer_rating": round(customer_rating / max(rated_count, 1), 2),
            "overall_score": round(
                (on_time / max(total, 1) * 40)
                + (1 - safety_incidents / max(total, 1)) * 30
                + fuel_efficiency / 10 * 15
                + (customer_rating / max(rated_count, 1)) / 5 * 15,
                1,
            ),
        }

    def revenue_trend_analysis(self, months: int = 6) -> dict:
        """Analyze revenue trends month over month."""
        if months < 1 or months > 60:
            raise ValidationError("Months must be between 1 and 60")
        records = self.list_unbound()
        monthly: dict[str, float] = {}
        for r in records:
            month = r.get("created_at", "")[:7]
            if month:
                monthly[month] = monthly.get(month, 0) + r.get("revenue", 0)
        sorted_months = sorted(monthly.keys())[-months:]
        revenues = [monthly[m] for m in sorted_months]
        if len(revenues) >= 2:
            growth = ((revenues[-1] - revenues[0]) / max(revenues[0], 1)) * 100
        else:
            growth = 0
        return {
            "months_analyzed": len(sorted_months),
            "monthly_revenue": {m: round(monthly[m], 2) for m in sorted_months},
            "total_revenue": round(sum(revenues), 2),
            "avg_monthly": round(sum(revenues) / max(len(revenues), 1), 2),
            "growth_pct": round(growth, 1),
            "trend": "growing" if growth > 5 else "declining" if growth < -5 else "stable",
        }
