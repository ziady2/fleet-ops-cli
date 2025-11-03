"""Advanced dispatch management and optimization."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class DispatchManagementManager(BaseManager):
    """Advanced dispatch management and load assignment."""

    COLLECTION_NAME = "dispatch_management"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"dispatch_id", "origin", "destination"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("dispatch_id", "")) > 100:
            raise ValidationError("dispatch_id too long (max 100)")
        if len(data.get("origin", "")) > 300:
            raise ValidationError("origin too long (max 300)")
        if len(data.get("destination", "")) > 300:
            raise ValidationError("destination too long (max 300)")
        if len(data.get("special_instructions", "")) > 2000:
            raise ValidationError("special_instructions too long (max 2000)")

    def _allowed_fields(self) -> set:
        return {
            "assigned_driver",
            "assigned_vehicle",
            "cargo_weight_kg",
            "customer_id",
            "delivery_window_end",
            "delivery_window_start",
            "destination",
            "dispatch_id",
            "dispatch_priority",
            "distance_km",
            "estimated_duration_hours",
            "notes",
            "origin",
            "pickup_time",
            "planned_route",
            "revenue",
            "special_instructions",
            "tags",
            "waypoints_count",
        }

    def workload_distribution(self) -> dict:
        """Analyze dispatch workload across drivers."""
        items = self.list_unbound()
        by_driver: dict[str, dict] = {}
        unassigned = 0
        for item in items:
            driver = item.get("assigned_driver", "")
            distance = float(item.get("distance_km", 0))
            duration = float(item.get("estimated_duration_hours", 0))
            weight = float(item.get("cargo_weight_kg", 0))
            revenue = float(item.get("revenue", 0))
            if not driver:
                unassigned += 1
                continue
            if driver not in by_driver:
                by_driver[driver] = {
                    "dispatches": 0,
                    "total_distance": 0.0,
                    "total_duration": 0.0,
                    "total_weight": 0.0,
                    "total_revenue": 0.0,
                }
            by_driver[driver]["dispatches"] += 1
            by_driver[driver]["total_distance"] += distance
            by_driver[driver]["total_duration"] += duration
            by_driver[driver]["total_weight"] += weight
            by_driver[driver]["total_revenue"] += revenue
        rankings: list[dict] = []
        for driver, data in by_driver.items():
            count = data["dispatches"]
            rankings.append(
                {
                    "driver_id": driver,
                    "dispatches": count,
                    "total_distance_km": round(data["total_distance"], 1),
                    "total_hours": round(data["total_duration"], 1),
                    "total_weight_kg": round(data["total_weight"], 1),
                    "revenue_per_dispatch": (round(data["total_revenue"] / count, 2) if count > 0 else 0.0),
                }
            )
        rankings.sort(key=lambda x: x["dispatches"], reverse=True)
        return {
            "total_dispatches": len(items),
            "unassigned": unassigned,
            "active_drivers": len(rankings),
            "driver_workload": rankings[:15],
        }

    def delivery_window_analysis(self) -> dict:
        """Analyze delivery window compliance."""
        items = self.list_unbound()
        by_priority: dict[str, dict] = {}
        total_with_window = 0
        for item in items:
            priority = item.get("dispatch_priority", "normal")
            has_window = bool(item.get("delivery_window_start") and item.get("delivery_window_end"))
            if priority not in by_priority:
                by_priority[priority] = {
                    "total": 0,
                    "with_window": 0,
                }
            by_priority[priority]["total"] += 1
            if has_window:
                by_priority[priority]["with_window"] += 1
                total_with_window += 1
        result: list[dict] = []
        for priority, data in by_priority.items():
            result.append(
                {
                    "priority": priority,
                    "total_dispatches": data["total"],
                    "with_delivery_window": data["with_window"],
                    "window_pct": (
                        round(
                            data["with_window"] / data["total"] * 100,
                            1,
                        )
                        if data["total"] > 0
                        else 0.0
                    ),
                }
            )
        return {
            "total_dispatches": len(items),
            "with_delivery_window": total_with_window,
            "by_priority": result,
        }

    def route_efficiency(self) -> dict:
        """Analyze route efficiency across dispatches."""
        items = self.list_unbound()
        total_distance = 0.0
        total_duration = 0.0
        total_waypoints = 0
        efficiency_data: list[dict] = []
        for item in items:
            distance = float(item.get("distance_km", 0))
            duration = float(item.get("estimated_duration_hours", 0))
            waypoints = int(item.get("waypoints_count", 0))
            revenue = float(item.get("revenue", 0))
            total_distance += distance
            total_duration += duration
            total_waypoints += waypoints
            if distance > 0 and duration > 0:
                speed = round(distance / duration, 1)
                rev_per_km = round(revenue / distance, 2) if distance > 0 else 0.0
                efficiency_data.append(
                    {
                        "dispatch_id": item.get("dispatch_id", ""),
                        "avg_speed_kmh": speed,
                        "revenue_per_km": rev_per_km,
                        "distance_km": distance,
                        "waypoints": waypoints,
                    }
                )
        efficiency_data.sort(key=lambda x: x["revenue_per_km"], reverse=True)
        return {
            "total_distance_km": round(total_distance, 1),
            "total_duration_hours": round(total_duration, 1),
            "avg_speed_kmh": (round(total_distance / total_duration, 1) if total_duration > 0 else 0.0),
            "total_waypoints": total_waypoints,
            "top_efficient_routes": efficiency_data[:10],
        }

    def revenue_analysis(self) -> dict:
        """Analyze dispatch revenue patterns."""
        items = self.list_unbound()
        total_revenue = 0.0
        by_customer: dict[str, float] = {}
        by_priority: dict[str, float] = {}
        for item in items:
            revenue = float(item.get("revenue", 0))
            customer = item.get("customer_id", "unknown")
            priority = item.get("dispatch_priority", "normal")
            total_revenue += revenue
            by_customer[customer] = by_customer.get(customer, 0) + revenue
            by_priority[priority] = by_priority.get(priority, 0) + revenue
        top_customers = sorted(
            [{"customer_id": k, "revenue": round(v, 2)} for k, v in by_customer.items()],
            key=lambda x: x["revenue"],  # type: ignore[arg-type,return-value]
            reverse=True,
        )[:10]
        return {
            "total_revenue": round(total_revenue, 2),
            "avg_revenue_per_dispatch": (round(total_revenue / len(items), 2) if items else 0.0),
            "by_priority": {k: round(v, 2) for k, v in by_priority.items()},
            "top_customers": top_customers,
        }

    def assign_dispatch(
        self,
        dispatch_id: str,
        driver_id: str,
        vehicle_id: str,
    ) -> dict:
        """Assign a driver and vehicle to a dispatch."""
        if not driver_id or len(driver_id) > 100:
            raise ValidationError("Valid driver_id required (max 100)")
        if not vehicle_id or len(vehicle_id) > 100:
            raise ValidationError("Valid vehicle_id required (max 100)")
        with self._guarded_write("assign_dispatch", dispatch_id) as items:
            item = next(
                (i for i in items if i["id"] == dispatch_id),
                None,
            )
            if not item:
                raise NotFoundError(f"Dispatch {dispatch_id} not found")
            item["assigned_driver"] = driver_id
            item["assigned_vehicle"] = vehicle_id
            item["updated_at"] = current_timestamp()
        self._audit(
            "assign_dispatch",
            dispatch_id,
            {
                "driver_id": driver_id,
                "vehicle_id": vehicle_id,
            },
        )
        return item
