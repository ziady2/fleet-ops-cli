"""Manager for analytics reports operations."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError


class AnalyticsDashboardManager(BaseManager):
    """Manage analytics reports."""

    COLLECTION_NAME = "analytics_reports"

    def _validate_data(self, data: dict) -> None:
        """Validate input data before creation."""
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

    def _allowed_fields(self) -> set:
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

    def get_by_type(self, report_type: str) -> list:
        """Get records by report_type."""
        items = self.list_unbound()
        return [i for i in items if i.get("report_type") == report_type]

    def get_recent_reports(self, limit: int = 10) -> list:
        """Get the most recent reports."""
        items = self.list_unbound()
        sorted_items = sorted(
            items, key=lambda r: r.get("created_at", ""), reverse=True
        )
        return sorted_items[:limit]

