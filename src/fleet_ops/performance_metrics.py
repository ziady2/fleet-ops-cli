"""Manager for performance records operations."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .validators import sanitize_text


class PerformanceMetricsManager(BaseManager):
    """Manage performance records."""

    COLLECTION_NAME = "performance_records"

    def _validate_data(self, data: dict) -> None:
        """Validate input data before creation."""
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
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

    def calculate_oee(self, vehicle_id: str) -> dict:
        """Calculate Overall Equipment Effectiveness for a vehicle."""
        records = self.list_unbound()
        vehicle_records = [r for r in records if r.get("vehicle_id") == vehicle_id]
        if not vehicle_records:
            return {"vehicle_id": vehicle_id, "status": "no_data"}
        total_planned = sum(r.get("planned_hours", 0) for r in vehicle_records)
        total_actual = sum(r.get("actual_operating_hours", 0) for r in vehicle_records)
        total_good_output = sum(r.get("good_deliveries", 0) for r in vehicle_records)
        total_output = sum(r.get("total_deliveries", 0) for r in vehicle_records)
        availability = total_actual / max(total_planned, 1)
        performance = total_output / max(total_actual * 2, 1)
        quality = total_good_output / max(total_output, 1)
        oee = availability * performance * quality * 100
        return {
            "vehicle_id": vehicle_id,
            "availability": round(availability * 100, 1),
            "performance": round(performance * 100, 1),
            "quality": round(quality * 100, 1),
            "oee": round(oee, 1),
            "world_class": oee >= 85,
            "rating": "world_class" if oee >= 85 else "good" if oee >= 60 else "average" if oee >= 40 else "poor",
        }

    def fleet_benchmark(self) -> dict:
        """Benchmark fleet performance metrics against targets."""
        records = self.list_unbound()
        metrics: dict[str, list[float]] = {
            "fuel_efficiency": [],
            "on_time_pct": [],
            "maintenance_cost": [],
            "utilization": [],
        }
        for r in records:
            if r.get("fuel_efficiency"):
                metrics["fuel_efficiency"].append(r["fuel_efficiency"])
            if r.get("on_time_pct") is not None:
                metrics["on_time_pct"].append(r["on_time_pct"])
            if r.get("maintenance_cost") is not None:
                metrics["maintenance_cost"].append(r["maintenance_cost"])
            if r.get("utilization") is not None:
                metrics["utilization"].append(r["utilization"])
        targets = {"fuel_efficiency": 7.0, "on_time_pct": 95, "maintenance_cost": 500, "utilization": 85}
        results = {}
        for key, values in metrics.items():
            if values:
                avg = sum(values) / len(values)
                target = targets[key]
                gap = avg - target if key != "maintenance_cost" else target - avg
                results[key] = {
                    "avg": round(avg, 2),
                    "target": target,
                    "gap": round(gap, 2),
                    "meets_target": gap >= 0,
                }
        return {
            "total_records": len(records),
            "benchmarks": results,
            "metrics_meeting_target": sum(1 for v in results.values() if v.get("meets_target")),
            "total_metrics": len(results),
        }

    def trend_analysis(self, metric_name: str, periods: int = 6) -> dict:
        """Analyze trends for a specific metric over time periods."""
        if periods < 2:
            raise ValidationError("Need at least 2 periods for trend analysis")
        if len(metric_name) > 50:
            raise ValidationError("metric_name too long (max 50)")
        records = self.list_unbound()
        monthly: dict[str, list] = {}
        for r in records:
            month = r.get("created_at", "")[:7]
            value = r.get(metric_name)
            if month and value is not None:
                monthly.setdefault(month, []).append(value)
        sorted_months = sorted(monthly.keys())[-periods:]
        averages = [sum(monthly[m]) / len(monthly[m]) for m in sorted_months]
        if len(averages) >= 2:
            change = ((averages[-1] - averages[0]) / max(abs(averages[0]), 0.01)) * 100
        else:
            change = 0
        return {
            "metric": metric_name,
            "periods": len(sorted_months),
            "values": [{"period": m, "avg": round(a, 2)} for m, a in zip(sorted_months, averages)],
            "overall_change_pct": round(change, 1),
            "direction": "improving" if change > 5 else "declining" if change < -5 else "stable",
        }
