"""Fleet operations shift management module."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .validators import sanitize_text


class ShiftManager(BaseManager):
    """Manager for shifts operations."""

    COLLECTION_NAME = "shifts"

    def _validate_data(self, data: dict) -> None:
        """Validate required fields and string lengths."""
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"driver_id", "end_time", "shift_date", "start_time"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("shift_type", "")) > 50:
            raise ValidationError("shift_type too long (max 50)")
        if len(data.get("route_id", "")) > 100:
            raise ValidationError("route_id too long (max 100)")
        if len(data.get("notes", "")) > 1000:
            raise ValidationError("notes too long (max 1000)")

    def _allowed_fields(self) -> set[str]:
        """Fields allowed in update operations."""
        return {
            "break_end",
            "break_start",
            "driver_id",
            "end_time",
            "notes",
            "overtime_approved",
            "route_id",
            "shift_date",
            "shift_type",
            "start_time",
            "tags",
            "vehicle_id",
        }

    def calculate_overtime(self, driver_id: str, week_start: str) -> dict:
        """Calculate overtime hours for a driver in a given week."""
        if len(driver_id) > 100:
            raise ValidationError("driver_id too long (max 100)")
        import datetime

        try:
            week_dt = datetime.datetime.fromisoformat(week_start.replace("Z", "+00:00"))
        except (ValueError, TypeError) as exc:
            raise ValidationError(f"Invalid date: {exc}") from exc
        week_end = week_dt + datetime.timedelta(days=7)
        items = self.list_unbound()
        weekly_shifts = [
            s
            for s in items
            if s.get("driver_id") == driver_id and week_start <= s.get("shift_date", "") < week_end.isoformat()[:10]
        ]
        total_hours = 0.0
        daily_hours: dict[str, float] = {}
        for shift in weekly_shifts:
            try:
                start = datetime.datetime.fromisoformat(shift.get("start_time", "").replace("Z", "+00:00"))
                end = datetime.datetime.fromisoformat(shift.get("end_time", "").replace("Z", "+00:00"))
                hours = max(0, (end - start).total_seconds() / 3600)
                b_start = shift.get("break_start", "")
                b_end = shift.get("break_end", "")
                if b_start and b_end:
                    bs = datetime.datetime.fromisoformat(b_start.replace("Z", "+00:00"))
                    be = datetime.datetime.fromisoformat(b_end.replace("Z", "+00:00"))
                    hours -= max(0, (be - bs).total_seconds() / 3600)
            except (ValueError, TypeError):
                hours = 0
            day = shift.get("shift_date", "unknown")
            daily_hours[day] = daily_hours.get(day, 0) + hours
            total_hours += hours
        regular_threshold = 40.0
        daily_threshold = 8.0
        weekly_overtime = max(0, total_hours - regular_threshold)
        daily_overtime = sum(max(0, h - daily_threshold) for h in daily_hours.values())
        overtime = max(weekly_overtime, daily_overtime)
        return {
            "driver_id": driver_id,
            "week_start": week_start,
            "total_hours": round(total_hours, 2),
            "regular_hours": round(min(total_hours, regular_threshold), 2),
            "overtime_hours": round(overtime, 2),
            "daily_breakdown": {k: round(v, 2) for k, v in daily_hours.items()},
        }

    def detect_fatigue_risk(self, driver_id: str) -> dict:
        """Detect potential driver fatigue based on shift patterns."""
        if len(driver_id) > 100:
            raise ValidationError("driver_id too long (max 100)")
        import datetime

        items = self.list_unbound()
        driver_shifts = sorted(
            [s for s in items if s.get("driver_id") == driver_id],
            key=lambda x: x.get("start_time", ""),
            reverse=True,
        )[:14]
        if len(driver_shifts) < 2:
            return {"driver_id": driver_id, "risk_level": "insufficient_data", "flags": []}
        flags: list[str] = []
        for shift in driver_shifts[:7]:
            try:
                start = datetime.datetime.fromisoformat(shift.get("start_time", "").replace("Z", "+00:00"))
                end = datetime.datetime.fromisoformat(shift.get("end_time", "").replace("Z", "+00:00"))
                hours = (end - start).total_seconds() / 3600
                if hours > 12:
                    flags.append(f"Extended shift ({round(hours, 1)}h) on {shift.get('shift_date')}")
            except (ValueError, TypeError):
                pass
        for i in range(len(driver_shifts) - 1):
            try:
                prev_end = datetime.datetime.fromisoformat(
                    driver_shifts[i + 1].get("end_time", "").replace("Z", "+00:00")
                )
                curr_start = datetime.datetime.fromisoformat(
                    driver_shifts[i].get("start_time", "").replace("Z", "+00:00")
                )
                rest = (curr_start - prev_end).total_seconds() / 3600
                if 0 < rest < 8:
                    flags.append(f"Short rest ({round(rest, 1)}h) before {driver_shifts[i].get('shift_date')}")
            except (ValueError, TypeError):
                pass
        consecutive = 0
        dates_worked = set(s.get("shift_date") for s in driver_shifts[:7])
        for i in range(7):
            d = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=i)).strftime("%Y-%m-%d")
            if d in dates_worked:
                consecutive += 1
            else:
                break
        if consecutive >= 6:
            flags.append(f"{consecutive} consecutive days worked")
        risk = "high" if len(flags) >= 3 else "medium" if len(flags) >= 1 else "low"
        return {
            "driver_id": driver_id,
            "risk_level": risk,
            "consecutive_days": consecutive,
            "flags": flags,
            "shifts_analyzed": len(driver_shifts),
        }

    def check_break_compliance(self, shift_id: str) -> dict:
        """Check if mandatory break requirements were met."""
        shift = self.get(shift_id)
        if not shift:
            raise NotFoundError(f"Shift {shift_id} not found")
        import datetime

        try:
            start = datetime.datetime.fromisoformat(shift.get("start_time", "").replace("Z", "+00:00"))
            end = datetime.datetime.fromisoformat(shift.get("end_time", "").replace("Z", "+00:00"))
            total_hours = (end - start).total_seconds() / 3600
        except (ValueError, TypeError):
            return {"shift_id": shift_id, "compliant": True, "reason": "unable to parse times"}
        break_minutes = 0.0
        b_start = shift.get("break_start", "")
        b_end = shift.get("break_end", "")
        if b_start and b_end:
            try:
                bs = datetime.datetime.fromisoformat(b_start.replace("Z", "+00:00"))
                be = datetime.datetime.fromisoformat(b_end.replace("Z", "+00:00"))
                break_minutes = max(0, (be - bs).total_seconds() / 60)
            except (ValueError, TypeError):
                pass
        required_break = 0
        if total_hours > 6:
            required_break = 30
        if total_hours > 10:
            required_break = 60
        compliant = break_minutes >= required_break
        return {
            "shift_id": shift_id,
            "total_hours": round(total_hours, 2),
            "break_minutes": round(break_minutes, 1),
            "required_break_minutes": required_break,
            "compliant": compliant,
            "deficit_minutes": max(0, required_break - break_minutes) if not compliant else 0,
        }

    def swap_shifts(self, shift_id_a: str, shift_id_b: str) -> dict:
        """Swap two shifts between drivers."""
        from .utils import current_timestamp

        with self._guarded_write("swap_shifts", shift_id_a) as items:
            shift_a = next((s for s in items if s["id"] == shift_id_a), None)
            shift_b = next((s for s in items if s["id"] == shift_id_b), None)
            if not shift_a:
                raise NotFoundError(f"Shift {shift_id_a} not found")
            if not shift_b:
                raise NotFoundError(f"Shift {shift_id_b} not found")
            driver_a = shift_a.get("driver_id")
            driver_b = shift_b.get("driver_id")
            shift_a["driver_id"] = driver_b
            shift_b["driver_id"] = driver_a
            shift_a["updated_at"] = current_timestamp()
            shift_b["updated_at"] = current_timestamp()
        self._audit(
            "swap_shifts",
            shift_id_a,
            {
                "shift_a": shift_id_a,
                "shift_b": shift_id_b,
                "driver_a": driver_a,
                "driver_b": driver_b,
            },
        )
        return {"shift_a": shift_a, "shift_b": shift_b}

    def get_coverage_gaps(self, route_id: str, date: str) -> list[dict]:
        """Find uncovered time periods for a route on a date."""
        if len(route_id) > 100:
            raise ValidationError("route_id too long (max 100)")
        import datetime

        items = self.list_unbound()
        route_shifts = sorted(
            [s for s in items if s.get("route_id") == route_id and s.get("shift_date") == date],
            key=lambda x: x.get("start_time", ""),
        )
        if not route_shifts:
            return [{"gap_start": f"{date}T00:00:00", "gap_end": f"{date}T23:59:59", "hours": 24.0}]
        gaps = []
        day_start = datetime.datetime.fromisoformat(f"{date}T00:00:00+00:00")
        day_end = datetime.datetime.fromisoformat(f"{date}T23:59:59+00:00")
        prev_end = day_start
        for shift in route_shifts:
            try:
                s_start = datetime.datetime.fromisoformat(shift.get("start_time", "").replace("Z", "+00:00"))
                s_end = datetime.datetime.fromisoformat(shift.get("end_time", "").replace("Z", "+00:00"))
            except (ValueError, TypeError):
                continue
            if s_start > prev_end:
                gap_hours = (s_start - prev_end).total_seconds() / 3600
                if gap_hours >= 0.5:
                    gaps.append(
                        {
                            "gap_start": prev_end.isoformat(),
                            "gap_end": s_start.isoformat(),
                            "hours": round(gap_hours, 2),
                        }
                    )
            prev_end = max(prev_end, s_end)
        if prev_end < day_end:
            gap_hours = (day_end - prev_end).total_seconds() / 3600
            if gap_hours >= 0.5:
                gaps.append(
                    {
                        "gap_start": prev_end.isoformat(),
                        "gap_end": day_end.isoformat(),
                        "hours": round(gap_hours, 2),
                    }
                )
        return gaps
