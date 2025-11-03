"""Fleet domain module: FleetDowntimeTrackerManager."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetDowntimeTrackerManager(BaseManager):
    """Manager for fleet downtime tracking and availability analysis."""

    COLLECTION_NAME = "fleet_downtime_tracker"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"vehicle_id", "downtime_reason", "start_time", "planned"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("vehicle_id", "")) > 50:
            raise ValidationError("vehicle_id too long (max 50)")
        if len(data.get("downtime_reason", "")) > 300:
            raise ValidationError("downtime_reason too long (max 300)")
        if len(data.get("start_time", "")) > 30:
            raise ValidationError("start_time too long (max 30)")
        if len(data.get("repair_facility", "")) > 200:
            raise ValidationError("repair_facility too long (max 200)")
        if len(data.get("technician_id", "")) > 50:
            raise ValidationError("technician_id too long (max 50)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        return {
            "vehicle_id",
            "downtime_reason",
            "start_time",
            "end_time",
            "planned",
            "duration_hours",
            "repair_cost",
            "repair_facility",
            "technician_id",
            "parts_replaced",
            "category",
            "notes",
            "tags",
        }

    def end_downtime(self, downtime_id: str, duration_hours: float) -> dict:
        if duration_hours <= 0:
            raise ValidationError("Duration must be positive")
        with self._guarded_write("end_downtime", downtime_id) as items:
            item = next((i for i in items if i["id"] == downtime_id), None)
            if not item:
                raise NotFoundError(f"Downtime {downtime_id} not found")
            item["end_time"] = current_timestamp()
            item["duration_hours"] = duration_hours
            item["updated_at"] = current_timestamp()
        self._audit("end_downtime", downtime_id, {"duration_hours": duration_hours})
        return item

    def calculate_vehicle_availability(self, vehicle_id: str, total_hours: float = 8760.0) -> dict:
        """Availability = (total_hours - downtime_hours) / total_hours * 100."""
        if total_hours <= 0:
            raise ValidationError("total_hours must be positive")
        items = self.list_unbound()
        downtimes = [i for i in items if i.get("vehicle_id") == vehicle_id]
        total_downtime = sum(
            d.get("duration_hours", 0) for d in downtimes if isinstance(d.get("duration_hours"), (int, float))
        )
        planned = sum(
            d.get("duration_hours", 0)
            for d in downtimes
            if d.get("planned") and isinstance(d.get("duration_hours"), (int, float))
        )
        unplanned = total_downtime - planned
        availability_pct = ((total_hours - total_downtime) / total_hours) * 100
        mtbf = total_hours / len(downtimes) if downtimes else total_hours
        return {
            "vehicle_id": vehicle_id,
            "total_hours": total_hours,
            "total_downtime_hours": round(total_downtime, 2),
            "planned_downtime_hours": round(planned, 2),
            "unplanned_downtime_hours": round(unplanned, 2),
            "availability_pct": round(max(availability_pct, 0), 2),
            "mtbf_hours": round(mtbf, 2),
            "incident_count": len(downtimes),
        }

    def get_fleet_availability_summary(self, total_hours: float = 8760.0) -> dict:
        """Fleet-wide availability metrics."""
        items = self.list_unbound()
        vehicle_downtimes: dict[str, float] = {}
        for item in items:
            vid = item.get("vehicle_id", "")
            dur = item.get("duration_hours", 0)
            if isinstance(dur, (int, float)):
                vehicle_downtimes[vid] = vehicle_downtimes.get(vid, 0) + dur
        if not vehicle_downtimes:
            return {"fleet_availability_pct": 100.0, "vehicle_count": 0}
        availabilities = []
        for vid, dt in vehicle_downtimes.items():
            avail = ((total_hours - dt) / total_hours) * 100
            availabilities.append(max(avail, 0))
        avg_availability = sum(availabilities) / len(availabilities)
        worst = min(availabilities)
        best = max(availabilities)
        return {
            "fleet_availability_pct": round(avg_availability, 2),
            "best_availability_pct": round(best, 2),
            "worst_availability_pct": round(worst, 2),
            "vehicle_count": len(vehicle_downtimes),
        }

    def get_top_downtime_reasons(self, limit: int = 10) -> list[dict]:
        """Most common downtime reasons ranked by total hours."""
        items = self.list_unbound()
        reason_hours: dict[str, dict] = {}
        for item in items:
            reason = item.get("downtime_reason", "unknown")
            dur = item.get("duration_hours", 0)
            if not isinstance(dur, (int, float)):
                dur = 0
            if reason not in reason_hours:
                reason_hours[reason] = {"total_hours": 0.0, "count": 0}
            reason_hours[reason]["total_hours"] += dur
            reason_hours[reason]["count"] += 1
        result = [
            {"reason": r, "total_hours": round(d["total_hours"], 2), "count": d["count"]}
            for r, d in reason_hours.items()
        ]
        result.sort(key=lambda x: x["total_hours"], reverse=True)
        return result[:limit]

    def get_active_downtimes(self) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if not i.get("end_time")]
