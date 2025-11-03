"""Manager for maintenance schedules operations."""

from .base_manager import BaseManager
from .constants import MAINTENANCE_PRIORITIES
from .exceptions import NotFoundError, ValidationError
from .validators import sanitize_text


class MaintenanceSchedulingManager(BaseManager):
    """Manage maintenance schedules."""

    COLLECTION_NAME = "maintenance_schedules"

    def _validate_data(self, data: dict) -> None:
        """Validate input data before creation."""
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {
            "maintenance_type",
            "priority",
            "scheduled_date",
            "vehicle_id",
        }
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("maintenance_type", "")) > 100:
            raise ValidationError("maintenance_type too long (max 100)")
        if len(data.get("description", "")) > 500:
            raise ValidationError("description too long (max 500)")
        if len(data.get("mechanic", "")) > 200:
            raise ValidationError("mechanic too long (max 200)")
        if len(data.get("facility", "")) > 200:
            raise ValidationError("facility too long (max 200)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        """Return fields allowed in update()."""
        return {
            "completed_date",
            "description",
            "estimated_cost",
            "facility",
            "maintenance_type",
            "mechanic",
            "mileage_trigger",
            "notes",
            "priority",
            "scheduled_date",
            "tags",
            "vehicle_id",
        }

    def complete_maintenance(self, schedule_id: str, completion_notes: str = "") -> dict:
        """Mark a maintenance schedule as completed."""
        from .utils import current_timestamp

        with self._guarded_write("complete_maintenance", schedule_id) as items:
            schedule = next((s for s in items if s["id"] == schedule_id), None)
            if not schedule:
                raise NotFoundError(f"Schedule {schedule_id} not found")
            schedule["completed_date"] = current_timestamp()
            schedule["completion_notes"] = completion_notes
            schedule["updated_at"] = current_timestamp()
        self._audit(
            "complete_maintenance",
            schedule_id,
            {"completion_notes": completion_notes},
        )
        return schedule

    def get_by_vehicle(self, vehicle_id: str) -> list[dict]:
        """Get records by vehicle_id."""
        items = self.list_unbound()
        return [i for i in items if i.get("vehicle_id") == vehicle_id]

    def get_by_priority(self, priority: str, strict: bool = False) -> list[dict]:
        """Get maintenance schedules filtered by priority."""
        if strict and priority not in MAINTENANCE_PRIORITIES:
            raise ValidationError(f"Unknown priority: {priority}. Valid: {MAINTENANCE_PRIORITIES}")
        items = self.list_unbound()
        return [s for s in items if s.get("priority") == priority]

    def get_overdue(self) -> list[dict]:
        """Get overdue maintenance schedules."""
        from .utils import current_timestamp

        now = current_timestamp()
        items = self.list_unbound()
        return [s for s in items if s.get("scheduled_date", "") < now and s.get("completed_date") is None]

    def reschedule(self, schedule_id: str, new_date: str) -> dict:
        """Reschedule a maintenance appointment."""
        from .utils import current_timestamp

        with self._guarded_write("reschedule", schedule_id) as items:
            schedule = next((s for s in items if s["id"] == schedule_id), None)
            if not schedule:
                raise NotFoundError(f"Schedule {schedule_id} not found")
            schedule["scheduled_date"] = new_date
            schedule["updated_at"] = current_timestamp()
        self._audit("reschedule", schedule_id, {"new_date": new_date})
        return schedule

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

    def predict_next_service(self, vehicle_id: str, interval_miles: float = 5000, daily_avg_miles: float = 150) -> dict:
        """Predict when the next service is due based on mileage patterns."""
        if interval_miles <= 0:
            raise ValidationError("Interval miles must be positive")
        if daily_avg_miles <= 0:
            raise ValidationError("Daily average miles must be positive")
        records = self.list_unbound()
        vehicle_records = sorted(
            [r for r in records if r.get("vehicle_id") == vehicle_id],
            key=lambda x: x.get("created_at", ""),
        )
        if not vehicle_records:
            return {"vehicle_id": vehicle_id, "status": "no_history"}
        last = vehicle_records[-1]
        last_mileage = last.get("mileage_at_service", 0)
        miles_since = daily_avg_miles * 30
        miles_until_service = max(0, interval_miles - miles_since)
        days_until_service = miles_until_service / max(daily_avg_miles, 1)
        return {
            "vehicle_id": vehicle_id,
            "last_service_mileage": last_mileage,
            "interval_miles": interval_miles,
            "estimated_miles_since": round(miles_since, 1),
            "miles_until_service": round(miles_until_service, 1),
            "days_until_service": round(days_until_service, 0),
            "urgency": "overdue" if miles_until_service <= 0 else "soon" if days_until_service < 7 else "scheduled",
        }

    def maintenance_cost_trend(self, vehicle_id: str) -> dict:
        """Analyze maintenance cost trends for a vehicle over time."""
        records = self.list_unbound()
        vehicle_records = sorted(
            [r for r in records if r.get("vehicle_id") == vehicle_id],
            key=lambda x: x.get("created_at", ""),
        )
        if len(vehicle_records) < 2:
            return {"vehicle_id": vehicle_id, "status": "insufficient_data"}
        costs = [r.get("cost", 0) for r in vehicle_records]
        total = sum(costs)
        avg = total / len(costs)
        first_half = costs[: len(costs) // 2]
        second_half = costs[len(costs) // 2 :]
        first_avg = sum(first_half) / max(len(first_half), 1)
        second_avg = sum(second_half) / max(len(second_half), 1)
        trend_pct = ((second_avg - first_avg) / max(first_avg, 1)) * 100
        return {
            "vehicle_id": vehicle_id,
            "total_cost": round(total, 2),
            "avg_cost": round(avg, 2),
            "service_count": len(costs),
            "min_cost": round(min(costs), 2),
            "max_cost": round(max(costs), 2),
            "trend_pct": round(trend_pct, 1),
            "trend_direction": "increasing" if trend_pct > 10 else "decreasing" if trend_pct < -10 else "stable",
        }

    def component_life_remaining(self, record_id: str, expected_life_miles: float = 50000) -> dict:
        """Estimate remaining useful life of a component."""
        if expected_life_miles <= 0:
            raise ValidationError("Expected life must be positive")
        records = self.list_unbound()
        record = next((r for r in records if r["id"] == record_id), None)
        if not record:
            raise NotFoundError(f"Record {record_id} not found")
        installed_mileage = record.get("mileage_at_service", 0)
        current_mileage = record.get("current_mileage", installed_mileage)
        miles_used = current_mileage - installed_mileage
        pct_used = (miles_used / expected_life_miles) * 100
        remaining = max(0, expected_life_miles - miles_used)
        return {
            "record_id": record_id,
            "component": record.get("service_type", "unknown"),
            "installed_mileage": installed_mileage,
            "current_mileage": current_mileage,
            "miles_used": round(miles_used, 1),
            "expected_life": expected_life_miles,
            "remaining_miles": round(remaining, 1),
            "pct_used": round(min(pct_used, 100), 1),
            "condition": "replace" if pct_used >= 90 else "worn" if pct_used >= 70 else "good",
        }

    def fleet_maintenance_budget(self, monthly_budget: float) -> dict:
        """Analyze fleet maintenance spending against budget."""
        if monthly_budget <= 0:
            raise ValidationError("Budget must be positive")
        records = self.list_unbound()
        total_spent = sum(r.get("cost", 0) for r in records)
        by_type: dict[str, float] = {}
        for r in records:
            stype = r.get("service_type", "general")
            by_type[stype] = by_type.get(stype, 0) + r.get("cost", 0)
        months = max(len(set(r.get("created_at", "")[:7] for r in records)), 1)
        monthly_avg = total_spent / months
        variance = ((monthly_avg - monthly_budget) / monthly_budget) * 100
        return {
            "total_spent": round(total_spent, 2),
            "months_tracked": months,
            "monthly_avg": round(monthly_avg, 2),
            "monthly_budget": monthly_budget,
            "budget_variance_pct": round(variance, 1),
            "over_budget": monthly_avg > monthly_budget,
            "top_categories": dict(sorted(by_type.items(), key=lambda x: x[1], reverse=True)[:5]),
        }
