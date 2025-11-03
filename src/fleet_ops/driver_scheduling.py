"""Manager for driver schedules operations."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, SchedulingConflictError, ValidationError
from .validators import sanitize_text


class DriverSchedulingManager(BaseManager):
    """Manage driver schedules."""

    COLLECTION_NAME = "driver_schedules"

    def _validate_data(self, data: dict) -> None:
        """Validate input data before creation."""
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"driver_id", "schedule_type", "shift_end", "shift_start"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("schedule_type", "")) > 50:
            raise ValidationError("schedule_type too long (max 50)")
        if len(data.get("approved_by", "")) > 200:
            raise ValidationError("approved_by too long (max 200)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        """Return fields allowed in update()."""
        return {
            "approved_by",
            "break_duration_minutes",
            "driver_id",
            "notes",
            "overtime_hours",
            "route_id",
            "schedule_status",
            "schedule_type",
            "shift_end",
            "shift_start",
            "tags",
            "vehicle_id",
        }

    def get_by_driver(self, driver_id: str) -> list[dict]:
        """Get records by driver_id."""
        items = self.list_unbound()
        return [i for i in items if i.get("driver_id") == driver_id]

    def approve_schedule(self, schedule_id: str, approver: str) -> dict:
        """Approve a driver schedule."""
        from .utils import current_timestamp

        with self._guarded_write("approve_schedule", schedule_id) as items:
            schedule = next((s for s in items if s["id"] == schedule_id), None)
            if not schedule:
                raise NotFoundError(f"Schedule {schedule_id} not found")
            schedule["approved_by"] = approver
            schedule["schedule_status"] = "approved"
            schedule["updated_at"] = current_timestamp()
        self._audit(
            "approve_schedule",
            schedule_id,
            {"approver": approver},
        )
        return schedule

    def get_conflicts(self, driver_id: str) -> list[dict]:
        """Get scheduling conflicts for a driver."""
        items = self.list_unbound()
        driver_schedules = [s for s in items if s.get("driver_id") == driver_id]
        conflicts = []
        for i, s1 in enumerate(driver_schedules):
            for s2 in driver_schedules[i + 1 :]:
                if s1.get("shift_start", "") < s2.get("shift_end", "") and s1.get("shift_end", "") > s2.get(
                    "shift_start", ""
                ):
                    conflicts.append({"schedule_1": s1["id"], "schedule_2": s2["id"]})
        return conflicts

    def check_no_conflicts(self, driver_id: str) -> None:
        """Raise SchedulingConflictError if the driver has scheduling conflicts."""
        conflicts = self.get_conflicts(driver_id)
        if conflicts:
            raise SchedulingConflictError(f"Driver {driver_id} has {len(conflicts)} scheduling conflict(s)")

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

    def calculate_hos_remaining(self, driver_id: str, hours_driven_today: float, hours_driven_week: float) -> dict:
        """Calculate Hours of Service remaining under FMCSA rules."""
        if hours_driven_today < 0 or hours_driven_week < 0:
            raise ValidationError("Hours driven cannot be negative")
        daily_limit = 11.0
        weekly_limit = 60.0
        daily_remaining = max(0, daily_limit - hours_driven_today)
        weekly_remaining = max(0, weekly_limit - hours_driven_week)
        effective_remaining = min(daily_remaining, weekly_remaining)
        return {
            "driver_id": driver_id,
            "hours_driven_today": hours_driven_today,
            "hours_driven_week": hours_driven_week,
            "daily_remaining": round(daily_remaining, 1),
            "weekly_remaining": round(weekly_remaining, 1),
            "effective_remaining": round(effective_remaining, 1),
            "needs_break": hours_driven_today >= 8,
            "needs_rest": daily_remaining <= 0 or weekly_remaining <= 0,
            "violation_risk": "high" if effective_remaining < 1 else "medium" if effective_remaining < 3 else "low",
        }

    def optimal_shift_assignment(self, available_drivers: list[str], shift_hours: float = 10) -> dict:
        """Assign drivers to shifts based on HOS availability."""
        if shift_hours <= 0 or shift_hours > 14:
            raise ValidationError("Shift hours must be between 0 and 14")
        drivers = self.list_unbound()
        eligible = []
        for did in available_drivers:
            driver = next((d for d in drivers if d.get("driver_id") == did), None)
            if driver:
                available = driver.get("hours_available", 11)
                if available >= shift_hours:
                    eligible.append(
                        {
                            "driver_id": did,
                            "hours_available": round(available, 1),
                            "experience_score": driver.get("experience_score", 50),
                        }
                    )
        eligible.sort(key=lambda x: x["experience_score"], reverse=True)
        return {
            "shift_hours": shift_hours,
            "drivers_requested": len(available_drivers),
            "eligible_drivers": len(eligible),
            "assignments": eligible[:5],
            "shortfall": max(0, 1 - len(eligible)),
        }

    def overtime_analysis(self) -> dict:
        """Analyze overtime hours across all drivers."""
        records = self.list_unbound()
        driver_hours: dict[str, float] = {}
        for r in records:
            did = r.get("driver_id", "")
            driver_hours[did] = driver_hours.get(did, 0) + r.get("hours_scheduled", 0)
        standard_hours = 40.0
        overtime_drivers = {k: round(v - standard_hours, 1) for k, v in driver_hours.items() if v > standard_hours}
        total_ot = sum(overtime_drivers.values())
        return {
            "total_drivers": len(driver_hours),
            "drivers_with_overtime": len(overtime_drivers),
            "total_overtime_hours": round(total_ot, 1),
            "avg_overtime_per_driver": round(total_ot / max(len(overtime_drivers), 1), 1),
            "overtime_rate": round(len(overtime_drivers) / max(len(driver_hours), 1) * 100, 1),
            "top_overtime": dict(sorted(overtime_drivers.items(), key=lambda x: x[1], reverse=True)[:5]),
        }
