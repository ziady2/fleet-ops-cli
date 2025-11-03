"""Fleet operations eld compliance module."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .validators import sanitize_text


class EldComplianceManager(BaseManager):
    """Manager for eld_records operations."""

    COLLECTION_NAME = "eld_records"

    def _validate_data(self, data: dict) -> None:
        """Validate required fields and string lengths."""
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"driver_id", "duty_status", "end_time", "record_date", "start_time"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("location", "")) > 500:
            raise ValidationError("location too long (max 500)")
        if len(data.get("annotation", "")) > 500:
            raise ValidationError("annotation too long (max 500)")
        if len(data.get("notes", "")) > 1000:
            raise ValidationError("notes too long (max 1000)")

    def _allowed_fields(self) -> set[str]:
        """Fields allowed in update operations."""
        return {
            "annotation",
            "co_driver_id",
            "driver_id",
            "duty_status",
            "end_time",
            "location",
            "notes",
            "odometer_end",
            "odometer_start",
            "record_date",
            "start_time",
            "tags",
            "vehicle_id",
        }

    def calculate_hos(self, driver_id: str, record_date: str) -> dict:
        """Calculate Hours of Service for a driver on a given date."""
        if len(driver_id) > 100:
            raise ValidationError("driver_id too long (max 100)")
        import datetime

        items = self.list_unbound()
        day_records = [r for r in items if r.get("driver_id") == driver_id and r.get("record_date") == record_date]
        driving_minutes = 0.0
        on_duty_minutes = 0.0
        off_duty_minutes = 0.0
        sleeper_minutes = 0.0
        for rec in day_records:
            try:
                start = datetime.datetime.fromisoformat(rec.get("start_time", "").replace("Z", "+00:00"))
                end = datetime.datetime.fromisoformat(rec.get("end_time", "").replace("Z", "+00:00"))
                minutes = max(0, (end - start).total_seconds() / 60)
            except (ValueError, TypeError):
                minutes = 0
            status = rec.get("duty_status", "")
            if status == "driving":
                driving_minutes += minutes
            elif status == "on_duty":
                on_duty_minutes += minutes
            elif status == "off_duty":
                off_duty_minutes += minutes
            elif status == "sleeper_berth":
                sleeper_minutes += minutes
        driving_hours = driving_minutes / 60
        on_duty_hours = (driving_minutes + on_duty_minutes) / 60
        driving_remaining = max(0, 11 - driving_hours)
        on_duty_remaining = max(0, 14 - on_duty_hours)
        violations: list[str] = []
        if driving_hours > 11:
            violations.append("11-hour driving limit exceeded")
        if on_duty_hours > 14:
            violations.append("14-hour on-duty limit exceeded")
        return {
            "driver_id": driver_id,
            "date": record_date,
            "driving_hours": round(driving_hours, 2),
            "on_duty_hours": round(on_duty_hours, 2),
            "off_duty_hours": round(off_duty_minutes / 60, 2),
            "sleeper_hours": round(sleeper_minutes / 60, 2),
            "driving_remaining": round(driving_remaining, 2),
            "on_duty_remaining": round(on_duty_remaining, 2),
            "violations": violations,
            "compliant": len(violations) == 0,
        }

    def check_70_hour_rule(self, driver_id: str) -> dict:
        """Check 70-hour/8-day rolling limit for a driver."""
        if len(driver_id) > 100:
            raise ValidationError("driver_id too long (max 100)")
        import datetime

        items = self.list_unbound()
        now = datetime.datetime.now(datetime.timezone.utc)
        cutoff = (now - datetime.timedelta(days=8)).isoformat()
        recent = [r for r in items if r.get("driver_id") == driver_id and r.get("record_date", "") >= cutoff[:10]]
        total_on_duty_minutes = 0.0
        for rec in recent:
            if rec.get("duty_status") in ("driving", "on_duty"):
                try:
                    start = datetime.datetime.fromisoformat(rec.get("start_time", "").replace("Z", "+00:00"))
                    end = datetime.datetime.fromisoformat(rec.get("end_time", "").replace("Z", "+00:00"))
                    total_on_duty_minutes += max(0, (end - start).total_seconds() / 60)
                except (ValueError, TypeError):
                    pass
        total_hours = total_on_duty_minutes / 60
        remaining = max(0, 70 - total_hours)
        return {
            "driver_id": driver_id,
            "period_days": 8,
            "total_on_duty_hours": round(total_hours, 2),
            "limit_hours": 70,
            "remaining_hours": round(remaining, 2),
            "violation": total_hours > 70,
        }

    def detect_30_minute_break_violation(self, driver_id: str, record_date: str) -> dict:
        """Check if driver took required 30-minute break after 8 hours driving."""
        if len(driver_id) > 100:
            raise ValidationError("driver_id too long (max 100)")
        import datetime

        items = self.list_unbound()
        day_records = sorted(
            [r for r in items if r.get("driver_id") == driver_id and r.get("record_date") == record_date],
            key=lambda x: x.get("start_time", ""),
        )
        cumulative_driving = 0.0

        violations: list[dict] = []
        for rec in day_records:
            status = rec.get("duty_status", "")
            try:
                start = datetime.datetime.fromisoformat(rec.get("start_time", "").replace("Z", "+00:00"))
                end = datetime.datetime.fromisoformat(rec.get("end_time", "").replace("Z", "+00:00"))
                duration_min = max(0, (end - start).total_seconds() / 60)
            except (ValueError, TypeError):
                continue
            if status in ("off_duty", "sleeper_berth") and duration_min >= 30:
                cumulative_driving = 0.0

                continue
            if status == "driving":
                cumulative_driving += duration_min
                if cumulative_driving > 480:
                    violations.append(
                        {
                            "at_time": rec.get("start_time"),
                            "cumulative_driving_hours": round(cumulative_driving / 60, 2),
                        }
                    )
        return {
            "driver_id": driver_id,
            "date": record_date,
            "violations": violations,
            "compliant": len(violations) == 0,
        }

    def add_annotation(self, record_id: str, annotation: str) -> dict:
        """Add an ELD annotation to a record."""
        if len(annotation) > 500:
            raise ValidationError("annotation too long (max 500)")
        from .utils import current_timestamp

        with self._guarded_write("add_annotation", record_id) as items:
            record = next((r for r in items if r["id"] == record_id), None)
            if not record:
                raise NotFoundError(f"Record {record_id} not found")
            annotations = record.get("annotations", [])
            annotations.append(
                {
                    "text": annotation,
                    "added_at": current_timestamp(),
                }
            )
            record["annotations"] = annotations
            record["updated_at"] = current_timestamp()
        self._audit("add_annotation", record_id, {"annotation_length": len(annotation)})
        return record

    def get_driver_log_summary(self, driver_id: str, start_date: str, end_date: str) -> dict:
        """Get a summary of driver ELD logs over a date range."""
        if len(driver_id) > 100:
            raise ValidationError("driver_id too long (max 100)")
        import datetime

        items = self.list_unbound()
        filtered = [
            r for r in items if r.get("driver_id") == driver_id and start_date <= r.get("record_date", "") <= end_date
        ]
        status_hours: dict[str, float] = {}
        total_miles = 0.0
        for rec in filtered:
            try:
                start = datetime.datetime.fromisoformat(rec.get("start_time", "").replace("Z", "+00:00"))
                end = datetime.datetime.fromisoformat(rec.get("end_time", "").replace("Z", "+00:00"))
                hours = max(0, (end - start).total_seconds() / 3600)
            except (ValueError, TypeError):
                hours = 0
            status = rec.get("duty_status", "unknown")
            status_hours[status] = status_hours.get(status, 0) + hours
            o_start = float(rec.get("odometer_start", 0))
            o_end = float(rec.get("odometer_end", 0))
            if o_end > o_start:
                total_miles += o_end - o_start
        unique_dates = set(r.get("record_date") for r in filtered)
        return {
            "driver_id": driver_id,
            "period": {"start": start_date, "end": end_date},
            "days_logged": len(unique_dates),
            "total_records": len(filtered),
            "hours_by_status": {k: round(v, 2) for k, v in status_hours.items()},
            "total_miles": round(total_miles, 1),
        }
