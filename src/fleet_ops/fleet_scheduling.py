"""Fleet scheduling and route assignment management."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetSchedulingManager(BaseManager):
    """Fleet scheduling and route assignment management."""

    COLLECTION_NAME = "fleet_schedules"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"driver_id", "route_id", "schedule_name", "vehicle_id"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("schedule_name", "")) > 200:
            raise ValidationError("schedule_name too long (max 200)")
        if len(data.get("vehicle_id", "")) > 100:
            raise ValidationError("vehicle_id too long (max 100)")
        if len(data.get("driver_id", "")) > 100:
            raise ValidationError("driver_id too long (max 100)")
        if len(data.get("delay_reason", "")) > 500:
            raise ValidationError("delay_reason too long (max 500)")

    def _allowed_fields(self) -> set:
        return {
            "actual_duration_hours",
            "completed",
            "customer_stops",
            "delay_minutes",
            "delay_reason",
            "distance_miles",
            "driver_id",
            "end_time",
            "estimated_duration_hours",
            "fuel_estimate_gallons",
            "load_weight_lbs",
            "notes",
            "priority",
            "route_id",
            "schedule_name",
            "shift_type",
            "start_time",
            "tags",
            "vehicle_id",
        }

    def schedule_utilization_rate(self) -> dict:
        """Compute schedule utilization rate."""
        items = self.list_unbound()
        total = len(items)
        completed = sum(1 for i in items if i.get("completed"))
        delayed = sum(1 for i in items if int(i.get("delay_minutes", 0)) > 0)
        avg_delay = 0.0
        if delayed > 0:
            total_delay = sum(int(i.get("delay_minutes", 0)) for i in items if int(i.get("delay_minutes", 0)) > 0)
            avg_delay = round(total_delay / delayed, 1)
        by_shift: dict[str, dict] = {}
        for item in items:
            shift = item.get("shift_type", "unknown")
            if shift not in by_shift:
                by_shift[shift] = {
                    "total": 0,
                    "completed": 0,
                    "delayed": 0,
                }
            by_shift[shift]["total"] += 1
            if item.get("completed"):
                by_shift[shift]["completed"] += 1
            if int(item.get("delay_minutes", 0)) > 0:
                by_shift[shift]["delayed"] += 1
        for data in by_shift.values():
            data["completion_rate"] = round(data["completed"] / data["total"] * 100, 1) if data["total"] > 0 else 0.0
        return {
            "total_schedules": total,
            "completed": completed,
            "completion_rate": (round(completed / total * 100, 1) if total > 0 else 0.0),
            "delayed_schedules": delayed,
            "avg_delay_minutes": avg_delay,
            "by_shift": by_shift,
        }

    def driver_workload_balance(self) -> dict:
        """Compute driver workload balance."""
        items = self.list_unbound()
        drivers: dict[str, dict] = {}
        for item in items:
            did = item.get("driver_id", "")
            if did not in drivers:
                drivers[did] = {
                    "schedules": 0,
                    "total_hours": 0.0,
                    "total_miles": 0.0,
                    "total_stops": 0,
                }
            drivers[did]["schedules"] += 1
            drivers[did]["total_hours"] += float(item.get("estimated_duration_hours", 0))
            drivers[did]["total_miles"] += float(item.get("distance_miles", 0))
            drivers[did]["total_stops"] += int(item.get("customer_stops", 0))
        if not drivers:
            return {"drivers": [], "balance_score": 0.0}
        hours_list = [d["total_hours"] for d in drivers.values()]
        avg_hours = sum(hours_list) / len(hours_list)
        variance = sum((h - avg_hours) ** 2 for h in hours_list) / len(hours_list)
        std_dev = variance**0.5
        balance_score = max(0, round(100 - std_dev * 10, 1))
        rankings = sorted(
            [{"driver_id": k, **v} for k, v in drivers.items()],
            key=lambda x: x["total_hours"],
            reverse=True,
        )
        return {
            "drivers": rankings,
            "avg_hours": round(avg_hours, 1),
            "std_dev": round(std_dev, 2),
            "balance_score": balance_score,
        }

    def route_efficiency_analysis(self) -> dict:
        """Compute route efficiency analysis."""
        items = self.list_unbound()
        routes: dict[str, dict] = {}
        for item in items:
            rid = item.get("route_id", "")
            if rid not in routes:
                routes[rid] = {
                    "trips": 0,
                    "total_est": 0.0,
                    "total_act": 0.0,
                    "total_miles": 0.0,
                    "total_fuel": 0.0,
                }
            routes[rid]["trips"] += 1
            routes[rid]["total_est"] += float(item.get("estimated_duration_hours", 0))
            routes[rid]["total_act"] += float(item.get("actual_duration_hours", 0))
            routes[rid]["total_miles"] += float(item.get("distance_miles", 0))
            routes[rid]["total_fuel"] += float(item.get("fuel_estimate_gallons", 0))
        result: list[dict] = []
        for rid, data in routes.items():
            est = data["total_est"]
            act = data["total_act"]
            efficiency = round(est / act * 100, 1) if act > 0 else 0.0
            mpg = round(data["total_miles"] / data["total_fuel"], 2) if data["total_fuel"] > 0 else 0.0
            result.append(
                {
                    "route_id": rid,
                    "trips": data["trips"],
                    "efficiency_pct": efficiency,
                    "avg_mpg": mpg,
                }
            )
        result.sort(key=lambda x: x["efficiency_pct"], reverse=True)
        return {"routes": result, "total_routes": len(result)}

    def delay_pattern_analysis(self) -> dict:
        """Compute delay pattern analysis."""
        items = self.list_unbound()
        reasons: dict[str, int] = {}
        by_shift: dict[str, int] = {}
        total_delay_min = 0
        delayed_count = 0
        for item in items:
            delay = int(item.get("delay_minutes", 0))
            if delay > 0:
                delayed_count += 1
                total_delay_min += delay
                reason = item.get("delay_reason", "unknown")
                reasons[reason] = reasons.get(reason, 0) + 1
                shift = item.get("shift_type", "unknown")
                by_shift[shift] = by_shift.get(shift, 0) + 1
        avg_delay = round(total_delay_min / delayed_count, 1) if delayed_count > 0 else 0.0
        top_reasons = sorted(reasons.items(), key=lambda x: x[1], reverse=True)[:5]
        return {
            "total_delayed": delayed_count,
            "total_delay_minutes": total_delay_min,
            "avg_delay_minutes": avg_delay,
            "top_reasons": [{"reason": r, "count": c} for r, c in top_reasons],
            "delays_by_shift": by_shift,
            "cost_estimate": round(total_delay_min / 60 * 75, 2),
        }

    def capacity_planning(self) -> dict:
        """Compute fleet capacity planning metrics."""
        items = self.list_unbound()
        total_weight = 0.0
        total_capacity_hours = 0.0
        utilized_hours = 0.0
        by_vehicle: dict[str, dict] = {}
        for item in items:
            weight = float(item.get("load_weight_lbs", 0))
            est_hours = float(item.get("estimated_duration_hours", 0))
            act_hours = float(item.get("actual_duration_hours", 0))
            vid = item.get("vehicle_id", "")
            total_weight += weight
            total_capacity_hours += est_hours
            utilized_hours += act_hours
            if vid not in by_vehicle:
                by_vehicle[vid] = {
                    "trips": 0,
                    "total_weight": 0.0,
                    "total_hours": 0.0,
                }
            by_vehicle[vid]["trips"] += 1
            by_vehicle[vid]["total_weight"] += weight
            by_vehicle[vid]["total_hours"] += act_hours
        utilization = round(utilized_hours / total_capacity_hours * 100, 1) if total_capacity_hours > 0 else 0.0
        vehicle_rankings = sorted(
            [{"vehicle_id": k, **v} for k, v in by_vehicle.items()],
            key=lambda x: x["total_hours"],
            reverse=True,
        )
        return {
            "total_scheduled_hours": round(total_capacity_hours, 1),
            "total_utilized_hours": round(utilized_hours, 1),
            "utilization_pct": utilization,
            "total_weight_moved_lbs": round(total_weight, 1),
            "vehicles_used": len(by_vehicle),
            "vehicle_rankings": vehicle_rankings[:10],
        }

    def mark_completed(self, schedule_id: str, actual_hours: float) -> dict:
        """Mark a schedule as completed."""
        if actual_hours < 0:
            raise ValidationError("Actual hours cannot be negative")
        with self._guarded_write("mark_completed", schedule_id) as items:
            item = next((i for i in items if i["id"] == schedule_id), None)
            if not item:
                raise NotFoundError(f"Schedule {schedule_id} not found")
            item["completed"] = True
            item["actual_duration_hours"] = actual_hours
            item["updated_at"] = current_timestamp()
        self._audit(
            "mark_completed",
            schedule_id,
            {"actual_hours": actual_hours},
        )
        return item
