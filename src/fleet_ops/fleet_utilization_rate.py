"""Fleet domain module: FleetUtilizationRateManager."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetUtilizationRateManager(BaseManager):
    """Manager for fleet vehicle utilization rate analysis."""

    COLLECTION_NAME = "fleet_utilization_rate"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"vehicle_id", "period", "available_hours", "utilized_hours"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("vehicle_id", "")) > 50:
            raise ValidationError("vehicle_id too long (max 50)")
        if len(data.get("period", "")) > 20:
            raise ValidationError("period too long (max 20)")
        avail = data.get("available_hours", 0)
        if not isinstance(avail, (int, float)) or avail <= 0:
            raise ValidationError("available_hours must be positive")
        util = data.get("utilized_hours", 0)
        if not isinstance(util, (int, float)) or util < 0:
            raise ValidationError("utilized_hours cannot be negative")
        if isinstance(avail, (int, float)) and isinstance(util, (int, float)) and util > avail:
            raise ValidationError("utilized_hours cannot exceed available_hours")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        return {
            "vehicle_id",
            "period",
            "available_hours",
            "utilized_hours",
            "idle_hours",
            "maintenance_hours",
            "deadhead_km",
            "loaded_km",
            "total_km",
            "trip_count",
            "revenue_generated",
            "notes",
            "tags",
        }

    def calculate_utilization(self, record_id: str) -> dict:
        """Calculate utilization rate and efficiency metrics."""
        item = self.get(record_id)
        if not item:
            raise NotFoundError(f"Record {record_id} not found")
        avail = item.get("available_hours", 0)
        utilized = item.get("utilized_hours", 0)
        idle = item.get("idle_hours", 0)
        maint = item.get("maintenance_hours", 0)
        loaded_km = item.get("loaded_km", 0)
        deadhead = item.get("deadhead_km", 0)
        total_km = item.get("total_km", 0)
        revenue = item.get("revenue_generated", 0)
        for name, val in [("avail", avail), ("utilized", utilized), ("idle", idle), ("maint", maint)]:
            if not isinstance(val, (int, float)):
                locals()[name] = 0
        if not isinstance(avail, (int, float)) or avail <= 0:
            return {"record_id": record_id, "error": "No available hours"}
        util_rate = (utilized / avail) * 100 if isinstance(utilized, (int, float)) else 0
        idle_rate = (idle / avail) * 100 if isinstance(idle, (int, float)) else 0
        maint_rate = (maint / avail) * 100 if isinstance(maint, (int, float)) else 0
        empty_mile_pct = 0.0
        if isinstance(total_km, (int, float)) and total_km > 0 and isinstance(deadhead, (int, float)):
            empty_mile_pct = (deadhead / total_km) * 100
        rev_per_hour = 0.0
        if isinstance(revenue, (int, float)) and isinstance(utilized, (int, float)) and utilized > 0:
            rev_per_hour = revenue / utilized
        return {
            "record_id": record_id,
            "utilization_rate_pct": round(util_rate, 2),
            "idle_rate_pct": round(idle_rate, 2),
            "maintenance_rate_pct": round(maint_rate, 2),
            "empty_mile_pct": round(empty_mile_pct, 2),
            "revenue_per_hour": round(rev_per_hour, 2),
        }

    def get_fleet_avg_utilization(self) -> dict:
        """Fleet-wide average utilization metrics."""
        items = self.list_unbound()
        util_rates = []
        for item in items:
            avail = item.get("available_hours", 0)
            utilized = item.get("utilized_hours", 0)
            if isinstance(avail, (int, float)) and avail > 0 and isinstance(utilized, (int, float)):
                util_rates.append((utilized / avail) * 100)
        if not util_rates:
            return {"avg_utilization_pct": 0.0, "vehicle_count": 0}
        avg = sum(util_rates) / len(util_rates)
        best = max(util_rates)
        worst = min(util_rates)
        return {
            "avg_utilization_pct": round(avg, 2),
            "best_utilization_pct": round(best, 2),
            "worst_utilization_pct": round(worst, 2),
            "vehicle_count": len(util_rates),
        }

    def get_underutilized_vehicles(self, threshold_pct: float = 50.0) -> list[dict]:
        items = self.list_unbound()
        result = []
        for item in items:
            avail = item.get("available_hours", 0)
            utilized = item.get("utilized_hours", 0)
            if isinstance(avail, (int, float)) and avail > 0 and isinstance(utilized, (int, float)):
                rate = (utilized / avail) * 100
                if rate < threshold_pct:
                    result.append(item)
        return result

    def update_hours(self, record_id: str, utilized_hours: float, idle_hours: float) -> dict:
        if utilized_hours < 0:
            raise ValidationError("Utilized hours cannot be negative")
        if idle_hours < 0:
            raise ValidationError("Idle hours cannot be negative")
        with self._guarded_write("update_hours", record_id) as items:
            item = next((i for i in items if i["id"] == record_id), None)
            if not item:
                raise NotFoundError(f"Record {record_id} not found")
            item["utilized_hours"] = utilized_hours
            item["idle_hours"] = idle_hours
            item["updated_at"] = current_timestamp()
        self._audit("update_hours", record_id, {"utilized_hours": utilized_hours, "idle_hours": idle_hours})
        return item
