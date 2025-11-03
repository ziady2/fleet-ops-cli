"""Domain manager for trip plans."""

import math

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp, generate_id
from .validators import sanitize_text


class TripPlanningManager(BaseManager):
    """Manager for trip plans operations."""

    COLLECTION_NAME = "trip_plans"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"destination", "departure_date", "origin"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(str(data.get("origin", ""))) > 200:
            raise ValidationError("origin too long (max 200)")
        if len(str(data.get("destination", ""))) > 200:
            raise ValidationError("destination too long (max 200)")
        if len(str(data.get("driver_id", ""))) > 50:
            raise ValidationError("driver_id too long (max 50)")
        if len(str(data.get("vehicle_id", ""))) > 50:
            raise ValidationError("vehicle_id too long (max 50)")
        if len(str(data.get("cargo_type", ""))) > 50:
            raise ValidationError("cargo_type too long (max 50)")
        if len(str(data.get("notes", ""))) > 500:
            raise ValidationError("notes too long (max 500)")
        if len(str(data.get("priority", ""))) > 20:
            raise ValidationError("priority too long (max 20)")

    def _allowed_fields(self) -> set[str]:
        return {
            "destination",
            "driver_id",
            "departure_date",
            "priority",
            "vehicle_id",
            "cargo_type",
            "origin",
            "notes",
            "arrival_date",
        }

    def add_waypoint(self, trip_id: str, location: str, lat: float, lon: float, stop_duration_min: int = 0) -> dict:
        """Add a waypoint to a trip plan."""
        if len(location) > 200:
            raise ValidationError("location too long (max 200)")
        if stop_duration_min < 0:
            raise ValidationError("stop_duration_min cannot be negative")
        with self._guarded_write("add_waypoint", trip_id) as items:
            trip = next((t for t in items if t["id"] == trip_id), None)
            if not trip:
                raise NotFoundError(f"Trip {trip_id} not found")
            waypoints = trip.get("waypoints", [])
            waypoints.append(
                {
                    "id": generate_id(),
                    "location": location,
                    "lat": lat,
                    "lon": lon,
                    "stop_duration_min": stop_duration_min,
                    "sequence": len(waypoints) + 1,
                }
            )
            trip["waypoints"] = waypoints
            trip["updated_at"] = current_timestamp()
        self._audit("add_waypoint", trip_id, {"location": location})
        return trip

    def calculate_route_distance(self, trip_id: str) -> dict:
        """Calculate total route distance using haversine between waypoints."""
        trips = self.list_unbound()
        trip = next((t for t in trips if t["id"] == trip_id), None)
        if not trip:
            raise NotFoundError(f"Trip {trip_id} not found")
        waypoints = trip.get("waypoints", [])
        if len(waypoints) < 2:
            return {"trip_id": trip_id, "total_km": 0, "segments": []}
        sorted_wp = sorted(waypoints, key=lambda w: w.get("sequence", 0))
        segments = []
        total_km = 0.0
        for i in range(len(sorted_wp) - 1):
            lat1 = math.radians(sorted_wp[i]["lat"])
            lon1 = math.radians(sorted_wp[i]["lon"])
            lat2 = math.radians(sorted_wp[i + 1]["lat"])
            lon2 = math.radians(sorted_wp[i + 1]["lon"])
            dlat = lat2 - lat1
            dlon = lon2 - lon1
            a = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
            c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
            dist = 6371.0 * c
            segments.append(
                {
                    "from": sorted_wp[i]["location"],
                    "to": sorted_wp[i + 1]["location"],
                    "distance_km": round(dist, 2),
                }
            )
            total_km += dist
        total_stop_time = sum(w.get("stop_duration_min", 0) for w in waypoints)
        avg_speed = 70.0
        driving_hours = total_km / avg_speed
        return {
            "trip_id": trip_id,
            "waypoint_count": len(sorted_wp),
            "total_km": round(total_km, 2),
            "total_miles": round(total_km * 0.621371, 2),
            "segments": segments,
            "estimated_driving_hours": round(driving_hours, 2),
            "total_stop_minutes": total_stop_time,
            "total_time_hours": round(driving_hours + total_stop_time / 60, 2),
        }

    def estimate_fuel_cost(self, trip_id: str, mpg: float = 6.5, fuel_price: float = 3.80) -> dict:
        """Estimate fuel cost for a trip based on distance and efficiency."""
        if mpg <= 0:
            raise ValidationError("MPG must be positive")
        if fuel_price <= 0:
            raise ValidationError("Fuel price must be positive")
        trips = self.list_unbound()
        trip = next((t for t in trips if t["id"] == trip_id), None)
        if not trip:
            raise NotFoundError(f"Trip {trip_id} not found")
        waypoints = trip.get("waypoints", [])
        if len(waypoints) < 2:
            return {"trip_id": trip_id, "fuel_cost": 0, "gallons_needed": 0}
        sorted_wp = sorted(waypoints, key=lambda w: w.get("sequence", 0))
        total_km = 0.0
        for i in range(len(sorted_wp) - 1):
            lat1 = math.radians(sorted_wp[i]["lat"])
            lon1 = math.radians(sorted_wp[i]["lon"])
            lat2 = math.radians(sorted_wp[i + 1]["lat"])
            lon2 = math.radians(sorted_wp[i + 1]["lon"])
            dlat = lat2 - lat1
            dlon = lon2 - lon1
            a = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
            c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
            total_km += 6371.0 * c
        total_miles = total_km * 0.621371
        gallons = total_miles / mpg
        cost = gallons * fuel_price
        return {
            "trip_id": trip_id,
            "total_miles": round(total_miles, 1),
            "mpg": mpg,
            "gallons_needed": round(gallons, 2),
            "fuel_price_per_gallon": fuel_price,
            "estimated_fuel_cost": round(cost, 2),
            "cost_per_mile": round(cost / max(total_miles, 1), 4),
        }

    def approve_trip(self, trip_id: str, approver_id: str) -> dict:
        """Approve a trip plan for execution."""
        if len(approver_id) > 50:
            raise ValidationError("approver_id too long (max 50)")
        with self._guarded_write("approve_trip", trip_id) as items:
            trip = next((t for t in items if t["id"] == trip_id), None)
            if not trip:
                raise NotFoundError(f"Trip {trip_id} not found")
            if trip.get("approved"):
                raise ValidationError("Trip already approved")
            waypoints = trip.get("waypoints", [])
            if len(waypoints) < 2:
                raise ValidationError("Trip must have at least 2 waypoints before approval")
            trip["approved"] = True
            trip["approved_by"] = approver_id
            trip["approved_at"] = current_timestamp()
            trip["updated_at"] = current_timestamp()
        self._audit("approve_trip", trip_id, {"approver": approver_id})
        return trip
