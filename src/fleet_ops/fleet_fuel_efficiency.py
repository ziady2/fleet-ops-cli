"""Fleet domain module: FleetFuelEfficiencyManager."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetFuelEfficiencyManager(BaseManager):
    """Manager for fleet fuel efficiency analysis operations."""

    COLLECTION_NAME = "fleet_fuel_efficiency"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"vehicle_id", "distance_km", "fuel_liters", "trip_date"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("vehicle_id", "")) > 50:
            raise ValidationError("vehicle_id too long (max 50)")
        dist = data.get("distance_km", 0)
        if not isinstance(dist, (int, float)) or dist <= 0:
            raise ValidationError("distance_km must be positive")
        fuel = data.get("fuel_liters", 0)
        if not isinstance(fuel, (int, float)) or fuel <= 0:
            raise ValidationError("fuel_liters must be positive")
        if len(data.get("trip_date", "")) > 30:
            raise ValidationError("trip_date too long (max 30)")
        if len(data.get("route_name", "")) > 200:
            raise ValidationError("route_name too long (max 200)")
        if len(data.get("driver_id", "")) > 50:
            raise ValidationError("driver_id too long (max 50)")
        if len(data.get("fuel_type", "")) > 30:
            raise ValidationError("fuel_type too long (max 30)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        return {
            "vehicle_id",
            "distance_km",
            "fuel_liters",
            "trip_date",
            "route_name",
            "driver_id",
            "fuel_type",
            "fuel_cost",
            "load_weight_kg",
            "terrain_type",
            "weather",
            "idle_time_minutes",
            "notes",
            "tags",
        }

    def calculate_efficiency(self, record_id: str) -> dict:
        """Calculate L/100km, km/L, and MPG for a trip record."""
        item = self.get(record_id)
        if not item:
            raise NotFoundError(f"Record {record_id} not found")
        dist = item.get("distance_km", 0)
        fuel = item.get("fuel_liters", 0)
        if not isinstance(dist, (int, float)) or dist <= 0:
            raise ValidationError("Invalid distance")
        if not isinstance(fuel, (int, float)) or fuel <= 0:
            raise ValidationError("Invalid fuel")
        liters_per_100km = (fuel / dist) * 100
        km_per_liter = dist / fuel
        mpg_us = km_per_liter * 2.35215
        mpg_imperial = km_per_liter * 2.82481
        cost_per_km = 0.0
        fuel_cost = item.get("fuel_cost", 0)
        if isinstance(fuel_cost, (int, float)) and fuel_cost > 0:
            cost_per_km = fuel_cost / dist
        return {
            "record_id": record_id,
            "liters_per_100km": round(liters_per_100km, 2),
            "km_per_liter": round(km_per_liter, 2),
            "mpg_us": round(mpg_us, 2),
            "mpg_imperial": round(mpg_imperial, 2),
            "cost_per_km": round(cost_per_km, 4),
        }

    def get_vehicle_average_efficiency(self, vehicle_id: str) -> dict:
        """Average fuel efficiency across all trips for a vehicle."""
        items = self.list_unbound()
        trips = [i for i in items if i.get("vehicle_id") == vehicle_id]
        if not trips:
            return {"vehicle_id": vehicle_id, "trip_count": 0, "avg_liters_per_100km": 0.0}
        total_dist = 0.0
        total_fuel = 0.0
        total_cost = 0.0
        for t in trips:
            d = t.get("distance_km", 0)
            f = t.get("fuel_liters", 0)
            c = t.get("fuel_cost", 0)
            if isinstance(d, (int, float)):
                total_dist += d
            if isinstance(f, (int, float)):
                total_fuel += f
            if isinstance(c, (int, float)):
                total_cost += c
        avg_l100 = (total_fuel / total_dist) * 100 if total_dist > 0 else 0.0
        avg_kpl = total_dist / total_fuel if total_fuel > 0 else 0.0
        cost_per_km = total_cost / total_dist if total_dist > 0 else 0.0
        return {
            "vehicle_id": vehicle_id,
            "trip_count": len(trips),
            "total_distance_km": round(total_dist, 2),
            "total_fuel_liters": round(total_fuel, 2),
            "avg_liters_per_100km": round(avg_l100, 2),
            "avg_km_per_liter": round(avg_kpl, 2),
            "cost_per_km": round(cost_per_km, 4),
        }

    def rank_vehicles_by_efficiency(self) -> list[dict]:
        """Rank all vehicles by fuel efficiency (best to worst L/100km)."""
        items = self.list_unbound()
        vehicle_stats: dict[str, dict] = {}
        for item in items:
            vid = item.get("vehicle_id", "")
            dist = item.get("distance_km", 0)
            fuel = item.get("fuel_liters", 0)
            if not isinstance(dist, (int, float)) or not isinstance(fuel, (int, float)):
                continue
            if vid not in vehicle_stats:
                vehicle_stats[vid] = {"total_dist": 0.0, "total_fuel": 0.0}
            vehicle_stats[vid]["total_dist"] += dist
            vehicle_stats[vid]["total_fuel"] += fuel
        rankings = []
        for vid, stats in vehicle_stats.items():
            if stats["total_dist"] > 0 and stats["total_fuel"] > 0:
                l100 = (stats["total_fuel"] / stats["total_dist"]) * 100
                rankings.append(
                    {
                        "vehicle_id": vid,
                        "liters_per_100km": round(l100, 2),
                        "total_distance_km": round(stats["total_dist"], 2),
                    }
                )
        rankings.sort(key=lambda x: x["liters_per_100km"])
        for idx, r in enumerate(rankings):
            r["rank"] = idx + 1
        return rankings

    def record_refuel(self, record_id: str, fuel_cost: float) -> dict:
        if fuel_cost < 0:
            raise ValidationError("Fuel cost cannot be negative")
        with self._guarded_write("record_refuel", record_id) as items:
            item = next((i for i in items if i["id"] == record_id), None)
            if not item:
                raise NotFoundError(f"Record {record_id} not found")
            item["fuel_cost"] = fuel_cost
            item["updated_at"] = current_timestamp()
        self._audit("record_refuel", record_id, {"fuel_cost": fuel_cost})
        return item

    def get_efficiency_trends(self, vehicle_id: str) -> list[dict]:
        """Per-trip efficiency trend for a vehicle, ordered by trip_date."""
        items = self.list_unbound()
        trips = [
            i
            for i in items
            if i.get("vehicle_id") == vehicle_id
            and isinstance(i.get("distance_km"), (int, float))
            and isinstance(i.get("fuel_liters"), (int, float))
            and i.get("distance_km", 0) > 0
            and i.get("fuel_liters", 0) > 0
        ]
        trips.sort(key=lambda x: x.get("trip_date", ""))
        trends = []
        for t in trips:
            l100 = (t["fuel_liters"] / t["distance_km"]) * 100
            trends.append(
                {
                    "trip_date": t.get("trip_date", ""),
                    "distance_km": t["distance_km"],
                    "fuel_liters": t["fuel_liters"],
                    "liters_per_100km": round(l100, 2),
                }
            )
        return trends
