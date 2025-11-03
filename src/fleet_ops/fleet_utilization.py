"""Fleet utilization and capacity management."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetUtilizationManager(BaseManager):
    """Fleet utilization and capacity management."""

    COLLECTION_NAME = "fleet_utilization"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"period", "vehicle_id", "vehicle_type"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("vehicle_id", "")) > 100:
            raise ValidationError("vehicle_id too long (max 100)")
        if len(data.get("vehicle_type", "")) > 100:
            raise ValidationError("vehicle_type too long (max 100)")
        if len(data.get("period", "")) > 50:
            raise ValidationError("period too long (max 50)")

    def _allowed_fields(self) -> set:
        return {
            "available_hours",
            "deadhead_miles",
            "downtime_hours",
            "driver_id",
            "fuel_consumed_gallons",
            "idle_hours",
            "loaded_miles",
            "maintenance_hours",
            "notes",
            "operating_hours",
            "payload_tons",
            "period",
            "revenue_generated",
            "scheduled_hours",
            "tags",
            "total_miles",
            "trips_completed",
            "vehicle_id",
            "vehicle_type",
        }

    def utilization_rate(self) -> dict:
        """Calculate fleet utilization rates."""
        items = self.list_unbound()
        total_available = 0.0
        total_operating = 0.0
        total_idle = 0.0
        total_maintenance = 0.0
        total_downtime = 0.0
        by_type: dict[str, dict] = {}
        for item in items:
            available = float(item.get("available_hours", 0))
            operating = float(item.get("operating_hours", 0))
            idle = float(item.get("idle_hours", 0))
            maint = float(item.get("maintenance_hours", 0))
            down = float(item.get("downtime_hours", 0))
            vtype = item.get("vehicle_type", "unknown")
            total_available += available
            total_operating += operating
            total_idle += idle
            total_maintenance += maint
            total_downtime += down
            if vtype not in by_type:
                by_type[vtype] = {
                    "available": 0.0,
                    "operating": 0.0,
                    "count": 0,
                }
            by_type[vtype]["available"] += available
            by_type[vtype]["operating"] += operating
            by_type[vtype]["count"] += 1
        type_rates = {}
        for vtype, data in by_type.items():
            type_rates[vtype] = {
                "utilization_pct": (
                    round(
                        data["operating"] / data["available"] * 100,
                        1,
                    )
                    if data["available"] > 0
                    else 0.0
                ),
                "vehicles": data["count"],
            }
        return {
            "overall_utilization_pct": (
                round(
                    total_operating / total_available * 100,
                    1,
                )
                if total_available > 0
                else 0.0
            ),
            "total_available_hours": round(total_available, 1),
            "total_operating_hours": round(total_operating, 1),
            "total_idle_hours": round(total_idle, 1),
            "total_maintenance_hours": round(total_maintenance, 1),
            "total_downtime_hours": round(total_downtime, 1),
            "by_vehicle_type": type_rates,
        }

    def revenue_per_mile(self) -> dict:
        """Calculate revenue efficiency per mile metrics."""
        items = self.list_unbound()
        total_revenue = 0.0
        total_miles = 0.0
        total_loaded = 0.0
        total_deadhead = 0.0
        by_vehicle: dict[str, dict] = {}
        for item in items:
            revenue = float(item.get("revenue_generated", 0))
            miles = float(item.get("total_miles", 0))
            loaded = float(item.get("loaded_miles", 0))
            deadhead = float(item.get("deadhead_miles", 0))
            vid = item.get("vehicle_id", "")
            total_revenue += revenue
            total_miles += miles
            total_loaded += loaded
            total_deadhead += deadhead
            if vid not in by_vehicle:
                by_vehicle[vid] = {
                    "revenue": 0.0,
                    "miles": 0.0,
                    "loaded": 0.0,
                }
            by_vehicle[vid]["revenue"] += revenue
            by_vehicle[vid]["miles"] += miles
            by_vehicle[vid]["loaded"] += loaded
        rankings: list[dict] = []
        for vid, data in by_vehicle.items():
            rpm = round(data["revenue"] / data["miles"], 2) if data["miles"] > 0 else 0.0
            loaded_pct = (
                round(
                    data["loaded"] / data["miles"] * 100,
                    1,
                )
                if data["miles"] > 0
                else 0.0
            )
            rankings.append(
                {
                    "vehicle_id": vid,
                    "revenue_per_mile": rpm,
                    "loaded_pct": loaded_pct,
                    "total_revenue": round(data["revenue"], 2),
                }
            )
        rankings.sort(
            key=lambda x: x["revenue_per_mile"],
            reverse=True,
        )
        deadhead_pct = round(total_deadhead / total_miles * 100, 1) if total_miles > 0 else 0.0
        return {
            "fleet_revenue_per_mile": (round(total_revenue / total_miles, 2) if total_miles > 0 else 0.0),
            "total_revenue": round(total_revenue, 2),
            "total_miles": round(total_miles, 1),
            "deadhead_pct": deadhead_pct,
            "loaded_mile_pct": (round(total_loaded / total_miles * 100, 1) if total_miles > 0 else 0.0),
            "vehicle_rankings": rankings[:10],
        }

    def capacity_analysis(self) -> dict:
        """Analyze fleet payload capacity utilization."""
        items = self.list_unbound()
        total_payload = 0.0
        total_trips = 0
        by_type: dict[str, dict] = {}
        for item in items:
            payload = float(item.get("payload_tons", 0))
            trips = int(item.get("trips_completed", 0))
            vtype = item.get("vehicle_type", "unknown")
            total_payload += payload
            total_trips += trips
            if vtype not in by_type:
                by_type[vtype] = {
                    "payload": 0.0,
                    "trips": 0,
                    "records": 0,
                }
            by_type[vtype]["payload"] += payload
            by_type[vtype]["trips"] += trips
            by_type[vtype]["records"] += 1
        result: dict[str, dict] = {}
        for vtype, data in by_type.items():
            avg_payload = round(data["payload"] / data["records"], 2) if data["records"] > 0 else 0.0
            avg_trips = round(data["trips"] / data["records"], 1) if data["records"] > 0 else 0.0
            result[vtype] = {
                "avg_payload_tons": avg_payload,
                "avg_trips": avg_trips,
                "total_payload_tons": round(data["payload"], 2),
            }
        return {
            "total_payload_tons": round(total_payload, 2),
            "total_trips": total_trips,
            "avg_payload_per_trip": (round(total_payload / total_trips, 2) if total_trips > 0 else 0.0),
            "by_vehicle_type": result,
        }

    def fuel_efficiency_by_utilization(self) -> dict:
        """Correlate fuel consumption with utilization."""
        items = self.list_unbound()
        efficiency_data: list[dict] = []
        for item in items:
            miles = float(item.get("total_miles", 0))
            fuel = float(item.get("fuel_consumed_gallons", 0))
            operating = float(item.get("operating_hours", 0))
            available = float(item.get("available_hours", 0))
            if miles > 0 and fuel > 0:
                mpg = round(miles / fuel, 2)
                utilization = round(operating / available * 100, 1) if available > 0 else 0.0
                efficiency_data.append(
                    {
                        "vehicle_id": item.get("vehicle_id", ""),
                        "mpg": mpg,
                        "utilization_pct": utilization,
                        "total_miles": miles,
                        "gallons_consumed": fuel,
                    }
                )
        efficiency_data.sort(key=lambda x: x["mpg"], reverse=True)
        avg_mpg = (
            round(
                sum(e["mpg"] for e in efficiency_data) / len(efficiency_data),
                2,
            )
            if efficiency_data
            else 0.0
        )
        return {
            "vehicles_analyzed": len(efficiency_data),
            "avg_mpg": avg_mpg,
            "most_efficient": (efficiency_data[:5] if efficiency_data else []),
            "least_efficient": (efficiency_data[-5:] if len(efficiency_data) >= 5 else efficiency_data),
        }

    def set_scheduled_hours(self, record_id: str, hours: float) -> dict:
        """Set scheduled operating hours for a vehicle."""
        if hours < 0:
            raise ValidationError("Hours cannot be negative")
        with self._guarded_write("set_scheduled_hours", record_id) as items:
            item = next(
                (i for i in items if i["id"] == record_id),
                None,
            )
            if not item:
                raise NotFoundError(f"Utilization record {record_id} not found")
            item["scheduled_hours"] = hours
            item["updated_at"] = current_timestamp()
        self._audit(
            "set_scheduled_hours",
            record_id,
            {"hours": hours},
        )
        return item
