"""Fleet capacity planning and demand forecasting."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetCapacityPlanningManager(BaseManager):
    """Fleet capacity planning and demand analysis."""

    COLLECTION_NAME = "fleet_capacity_planning"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"planning_period", "region", "vehicle_class"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("planning_period", "")) > 50:
            raise ValidationError("planning_period too long (max 50)")
        if len(data.get("region", "")) > 200:
            raise ValidationError("region too long (max 200)")
        if len(data.get("vehicle_class", "")) > 100:
            raise ValidationError("vehicle_class too long (max 100)")

    def _allowed_fields(self) -> set:
        return {
            "actual_demand",
            "available_vehicles",
            "avg_load_factor_pct",
            "demand_forecast",
            "downtime_hours",
            "maintenance_slots",
            "notes",
            "peak_demand",
            "planning_period",
            "region",
            "required_vehicles",
            "revenue_per_vehicle",
            "shortage_count",
            "surplus_count",
            "tags",
            "total_capacity_tons",
            "utilization_pct",
            "vehicle_class",
        }

    def capacity_overview(self) -> dict:
        """Generate fleet capacity overview."""
        items = self.list_unbound()
        total_available = 0
        total_required = 0
        total_shortage = 0
        total_surplus = 0
        by_region: dict[str, dict] = {}
        for item in items:
            available = int(item.get("available_vehicles", 0))
            required = int(item.get("required_vehicles", 0))
            shortage = int(item.get("shortage_count", 0))
            surplus = int(item.get("surplus_count", 0))
            region = item.get("region", "unknown")
            total_available += available
            total_required += required
            total_shortage += shortage
            total_surplus += surplus
            if region not in by_region:
                by_region[region] = {
                    "available": 0,
                    "required": 0,
                    "shortage": 0,
                }
            by_region[region]["available"] += available
            by_region[region]["required"] += required
            by_region[region]["shortage"] += shortage
        region_summary: list[dict] = []
        for region, data in by_region.items():
            region_summary.append(
                {
                    "region": region,
                    "available": data["available"],
                    "required": data["required"],
                    "gap": data["available"] - data["required"],
                    "shortage": data["shortage"],
                }
            )
        region_summary.sort(key=lambda x: x["shortage"], reverse=True)
        return {
            "total_available": total_available,
            "total_required": total_required,
            "total_shortage": total_shortage,
            "total_surplus": total_surplus,
            "by_region": region_summary,
        }

    def utilization_forecast(self) -> dict:
        """Forecast fleet utilization trends."""
        items = self.list_unbound()
        by_class: dict[str, dict] = {}
        utilizations: list[float] = []
        for item in items:
            vclass = item.get("vehicle_class", "unknown")
            util = float(item.get("utilization_pct", 0))
            load = float(item.get("avg_load_factor_pct", 0))
            revenue = float(item.get("revenue_per_vehicle", 0))
            utilizations.append(util)
            if vclass not in by_class:
                by_class[vclass] = {
                    "count": 0,
                    "util_sum": 0.0,
                    "load_sum": 0.0,
                    "revenue_sum": 0.0,
                }
            by_class[vclass]["count"] += 1
            by_class[vclass]["util_sum"] += util
            by_class[vclass]["load_sum"] += load
            by_class[vclass]["revenue_sum"] += revenue
        class_summary: list[dict] = []
        for vclass, data in by_class.items():
            count = data["count"]
            class_summary.append(
                {
                    "vehicle_class": vclass,
                    "records": count,
                    "avg_utilization_pct": round(data["util_sum"] / count, 1),
                    "avg_load_factor_pct": round(data["load_sum"] / count, 1),
                    "avg_revenue_per_vehicle": round(data["revenue_sum"] / count, 2),
                }
            )
        fleet_avg_util = round(sum(utilizations) / len(utilizations), 1) if utilizations else 0.0
        return {
            "fleet_avg_utilization_pct": fleet_avg_util,
            "by_vehicle_class": class_summary,
        }

    def demand_vs_supply(self) -> dict:
        """Compare demand forecasts against available supply."""
        items = self.list_unbound()
        forecast_data: list[dict] = []
        total_demand = 0
        total_actual = 0
        for item in items:
            forecast = int(item.get("demand_forecast", 0))
            actual = int(item.get("actual_demand", 0))
            peak = int(item.get("peak_demand", 0))
            available = int(item.get("available_vehicles", 0))
            total_demand += forecast
            total_actual += actual
            accuracy = round((1 - abs(forecast - actual) / forecast) * 100, 1) if forecast > 0 else 0.0
            forecast_data.append(
                {
                    "region": item.get("region", ""),
                    "vehicle_class": item.get("vehicle_class", ""),
                    "forecast": forecast,
                    "actual": actual,
                    "peak": peak,
                    "available": available,
                    "accuracy_pct": accuracy,
                }
            )
        return {
            "total_forecast_demand": total_demand,
            "total_actual_demand": total_actual,
            "forecast_accuracy_pct": (
                round(
                    (1 - abs(total_demand - total_actual) / total_demand) * 100,
                    1,
                )
                if total_demand > 0
                else 0.0
            ),
            "details": forecast_data[:15],
        }

    def downtime_impact(self) -> dict:
        """Analyze downtime impact on fleet capacity."""
        items = self.list_unbound()
        total_downtime = 0.0
        total_maintenance = 0
        by_class: dict[str, float] = {}
        for item in items:
            downtime = float(item.get("downtime_hours", 0))
            maintenance = int(item.get("maintenance_slots", 0))
            vclass = item.get("vehicle_class", "unknown")
            total_downtime += downtime
            total_maintenance += maintenance
            by_class[vclass] = by_class.get(vclass, 0) + downtime
        return {
            "total_downtime_hours": round(total_downtime, 1),
            "total_maintenance_slots": total_maintenance,
            "downtime_by_class": {k: round(v, 1) for k, v in by_class.items()},
        }

    def adjust_capacity(self, record_id: str, available: int, required: int) -> dict:
        """Adjust capacity planning numbers."""
        if available < 0:
            raise ValidationError("available cannot be negative")
        if required < 0:
            raise ValidationError("required cannot be negative")
        with self._guarded_write("adjust_capacity", record_id) as items:
            item = next((i for i in items if i["id"] == record_id), None)
            if not item:
                raise NotFoundError(f"Record {record_id} not found")
            item["available_vehicles"] = available
            item["required_vehicles"] = required
            gap = available - required
            item["surplus_count"] = max(0, gap)
            item["shortage_count"] = max(0, -gap)
            item["updated_at"] = current_timestamp()
        self._audit(
            "adjust_capacity",
            record_id,
            {"available": available, "required": required},
        )
        return item
