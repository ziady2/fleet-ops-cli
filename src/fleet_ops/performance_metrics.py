"""Manager for performance records operations."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError


class PerformanceMetricsManager(BaseManager):
    """Manage performance records."""

    COLLECTION_NAME = "performance_records"

    def _validate_data(self, data: dict) -> None:
        """Validate input data before creation."""
        required = {"entity_id", "entity_type", "metric_name", "metric_value"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("entity_type", "")) > 50:
            raise ValidationError("entity_type too long (max 50)")
        if len(data.get("metric_name", "")) > 100:
            raise ValidationError("metric_name too long (max 100)")
        if len(data.get("rating", "")) > 20:
            raise ValidationError("rating too long (max 20)")
        if len(data.get("calculated_by", "")) > 200:
            raise ValidationError("calculated_by too long (max 200)")
        if len(data.get("methodology", "")) > 200:
            raise ValidationError("methodology too long (max 200)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        """Return fields allowed in update()."""
        return {
            "benchmark",
            "calculated_by",
            "entity_id",
            "entity_type",
            "methodology",
            "metric_name",
            "metric_value",
            "notes",
            "period_end",
            "period_start",
            "rating",
            "tags",
        }

    def get_by_entity(self, entity_id: str) -> list[dict]:
        """Get records by entity_id."""
        items = self.list_unbound()
        return [i for i in items if i.get("entity_id") == entity_id]

    def get_by_metric(self, metric_name: str) -> list[dict]:
        """Get records by metric_name."""
        items = self.list_unbound()
        return [i for i in items if i.get("metric_name") == metric_name]

    def get_top_performers(self, metric_name: str, limit: int = 10) -> list[dict]:
        """Get top performing entities for a given metric."""
        items = self.list_unbound()
        filtered = [i for i in items if i.get("metric_name") == metric_name]
        sorted_items = sorted(
            filtered,
            key=lambda r: r.get("metric_value", 0),
            reverse=True,
        )
        return sorted_items[:limit]

    def update_rating(self, record_id: str, rating: str) -> dict:
        """Update the rating for a performance record."""
        from .utils import current_timestamp

        if len(rating) > 20:
            raise ValidationError("rating too long (max 20)")
        with self._guarded_write("update_rating", record_id) as items:
            record = next((r for r in items if r["id"] == record_id), None)
            if not record:
                raise NotFoundError(f"Performance record {record_id} not found")
            record["rating"] = rating
            record["updated_at"] = current_timestamp()
        self._audit("update_rating", record_id, {"rating": rating})
        return record

    def record_benchmark(self, record_id: str, benchmark: float) -> dict:
        """Set a benchmark value for comparison."""
        from .utils import current_timestamp

        with self._guarded_write("record_benchmark", record_id) as items:
            record = next((r for r in items if r["id"] == record_id), None)
            if not record:
                raise NotFoundError(f"Performance record {record_id} not found")
            record["benchmark"] = benchmark
            record["updated_at"] = current_timestamp()
        self._audit("record_benchmark", record_id, {"benchmark": benchmark})
        return record
