"""Fleet depot operations management."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetDepotOperationsManager(BaseManager):
    """Fleet depot operations and facility management."""

    COLLECTION_NAME = "fleet_depot_operations"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"depot_name", "location", "depot_type"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("depot_name", "")) > 200:
            raise ValidationError("depot_name too long (max 200)")
        if len(data.get("location", "")) > 300:
            raise ValidationError("location too long (max 300)")
        if len(data.get("depot_type", "")) > 50:
            raise ValidationError("depot_type too long (max 50)")

    def _allowed_fields(self) -> set:
        return {
            "bay_count",
            "daily_throughput",
            "depot_name",
            "depot_type",
            "fuel_capacity_liters",
            "location",
            "maintenance_bays",
            "notes",
            "operating_hours",
            "staff_count",
            "tags",
            "total_area_sqm",
            "vehicle_capacity",
            "vehicles_assigned",
            "wash_bays",
        }

    def depot_overview(self) -> dict:
        """Overview of fleet depot operations."""
        items = self.list_unbound()
        total_capacity = 0
        total_assigned = 0
        total_staff = 0
        by_type: dict[str, dict] = {}
        for item in items:
            cap = int(item.get("vehicle_capacity", 0))
            assigned = int(item.get("vehicles_assigned", 0))
            staff = int(item.get("staff_count", 0))
            dtype = item.get("depot_type", "general")
            total_capacity += cap
            total_assigned += assigned
            total_staff += staff
            if dtype not in by_type:
                by_type[dtype] = {
                    "count": 0,
                    "capacity": 0,
                    "assigned": 0,
                }
            by_type[dtype]["count"] += 1
            by_type[dtype]["capacity"] += cap
            by_type[dtype]["assigned"] += assigned
        result: list[dict] = []
        for dtype, data in by_type.items():
            util = round(data["assigned"] / data["capacity"] * 100, 1) if data["capacity"] > 0 else 0.0
            result.append(
                {
                    "depot_type": dtype,
                    "depots": data["count"],
                    "capacity": data["capacity"],
                    "utilization_pct": util,
                }
            )
        return {
            "total_depots": len(items),
            "total_vehicle_capacity": total_capacity,
            "total_vehicles_assigned": total_assigned,
            "total_staff": total_staff,
            "by_type": result,
        }

    def throughput_analysis(self) -> dict:
        """Analyze depot throughput performance."""
        items = self.list_unbound()
        throughputs: list[dict] = []
        total_daily = 0
        for item in items:
            daily = int(item.get("daily_throughput", 0))
            bays = int(item.get("bay_count", 0))
            total_daily += daily
            if bays > 0:
                throughputs.append(
                    {
                        "depot_name": item.get("depot_name", ""),
                        "daily_throughput": daily,
                        "bays": bays,
                        "throughput_per_bay": round(daily / bays, 1),
                    }
                )
        throughputs.sort(key=lambda x: x["throughput_per_bay"], reverse=True)
        return {
            "total_daily_throughput": total_daily,
            "depot_efficiency": throughputs[:10],
        }

    def facility_summary(self) -> dict:
        """Summarize depot facilities."""
        items = self.list_unbound()
        total_area = 0.0
        total_maint_bays = 0
        total_wash_bays = 0
        total_fuel_cap = 0.0
        for item in items:
            total_area += float(item.get("total_area_sqm", 0))
            total_maint_bays += int(item.get("maintenance_bays", 0))
            total_wash_bays += int(item.get("wash_bays", 0))
            total_fuel_cap += float(item.get("fuel_capacity_liters", 0))
        return {
            "total_area_sqm": round(total_area, 1),
            "total_maintenance_bays": total_maint_bays,
            "total_wash_bays": total_wash_bays,
            "total_fuel_capacity_liters": round(total_fuel_cap, 1),
        }

    def staffing_analysis(self) -> dict:
        """Analyze depot staffing levels."""
        items = self.list_unbound()
        by_depot: list[dict] = []
        for item in items:
            staff = int(item.get("staff_count", 0))
            assigned = int(item.get("vehicles_assigned", 0))
            ratio = round(assigned / staff, 1) if staff > 0 else 0.0
            by_depot.append(
                {
                    "depot_name": item.get("depot_name", ""),
                    "staff": staff,
                    "vehicles": assigned,
                    "vehicles_per_staff": ratio,
                }
            )
        by_depot.sort(key=lambda x: x["vehicles_per_staff"], reverse=True)
        return {"staffing": by_depot}

    def update_throughput(self, depot_id: str, daily_throughput: int) -> dict:
        """Update depot daily throughput."""
        if daily_throughput < 0:
            raise ValidationError("Throughput cannot be negative")
        with self._guarded_write("update_throughput", depot_id) as items:
            item = next((i for i in items if i["id"] == depot_id), None)
            if not item:
                raise NotFoundError(f"Depot {depot_id} not found")
            item["daily_throughput"] = daily_throughput
            item["updated_at"] = current_timestamp()
        self._audit(
            "update_throughput",
            depot_id,
            {"daily_throughput": daily_throughput},
        )
        return item
