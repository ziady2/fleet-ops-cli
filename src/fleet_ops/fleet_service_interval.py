"""Fleet domain module: FleetServiceIntervalManager."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetServiceIntervalManager(BaseManager):
    """Manager for fleet service interval operations."""

    COLLECTION_NAME = "fleet_service_interval"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"interval_days", "interval_km", "service_type", "vehicle_id"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("vehicle_id", "")) > 50:
            raise ValidationError("vehicle_id too long (max 50)")
        if len(data.get("service_type", "")) > 100:
            raise ValidationError("service_type too long (max 100)")
        if len(data.get("severity", "")) > 20:
            raise ValidationError("severity too long (max 20)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        return {
            "current_km",
            "estimated_cost",
            "interval_days",
            "interval_km",
            "last_service_date",
            "last_service_km",
            "next_due_date",
            "next_due_km",
            "notes",
            "overdue",
            "service_type",
            "severity",
            "tags",
            "vehicle_id",
        }

    def check_overdue_services(self) -> list[dict]:
        """Find services past their interval threshold."""
        items = self.list_unbound()
        overdue = []
        for item in items:
            interval_km = item.get("interval_km", 0)
            last_km = item.get("last_service_km", 0)
            current_km = item.get("current_km", 0)
            if not all(isinstance(v, (int, float)) for v in (interval_km, last_km, current_km)):
                continue
            km_since = current_km - last_km
            if km_since >= interval_km and interval_km > 0:
                overdue_by_km = km_since - interval_km
                overdue_pct = (km_since / interval_km) * 100 - 100
                overdue.append(
                    {
                        **item,
                        "km_since_service": round(km_since, 2),
                        "overdue_by_km": round(overdue_by_km, 2),
                        "overdue_pct": round(overdue_pct, 2),
                    }
                )
        overdue.sort(key=lambda x: x.get("overdue_pct", 0), reverse=True)
        return overdue

    def calculate_service_cost_forecast(self, vehicle_id: str, months: int = 12) -> dict:
        """Forecast service costs based on intervals."""
        if months <= 0:
            raise ValidationError("months must be positive")
        items = self.list_unbound()
        services = [i for i in items if i.get("vehicle_id") == vehicle_id]
        total_estimated = 0.0
        service_schedule = []
        for svc in services:
            interval_days = svc.get("interval_days", 0)
            cost = svc.get("estimated_cost", 0)
            if isinstance(interval_days, (int, float)) and interval_days > 0 and isinstance(cost, (int, float)):
                occurrences = (months * 30) / interval_days
                svc_cost = occurrences * cost
                total_estimated += svc_cost
                service_schedule.append(
                    {
                        "service_type": svc.get("service_type", ""),
                        "occurrences": round(occurrences, 1),
                        "estimated_cost": round(svc_cost, 2),
                    }
                )
        return {
            "vehicle_id": vehicle_id,
            "forecast_months": months,
            "total_estimated_cost": round(total_estimated, 2),
            "services": service_schedule,
        }

    def get_services_by_vehicle(self, vehicle_id: str) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if i.get("vehicle_id") == vehicle_id]

    def update_mileage(self, interval_id: str, current_km: float) -> dict:
        if current_km < 0:
            raise ValidationError("Mileage cannot be negative")
        with self._guarded_write("update_mileage", interval_id) as items:
            item = next((i for i in items if i["id"] == interval_id), None)
            if not item:
                raise NotFoundError(f"Interval {interval_id} not found")
            item["current_km"] = current_km
            interval = item.get("interval_km", 0)
            last = item.get("last_service_km", 0)
            if isinstance(interval, (int, float)) and isinstance(last, (int, float)) and interval > 0:
                item["overdue"] = (current_km - last) >= interval
            item["updated_at"] = current_timestamp()
        self._audit("update_mileage", interval_id, {"current_km": current_km})
        return item
