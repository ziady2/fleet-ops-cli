"""Manager for routes operations."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError


class RoutePlanningManager(BaseManager):
    """Manage routes."""

    COLLECTION_NAME = "routes"

    def _validate_data(self, data: dict) -> None:
        """Validate input data before creation."""
        required = {"destination", "distance_km", "name", "origin"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("name", "")) > 200:
            raise ValidationError("name too long (max 200)")
        if len(data.get("origin", "")) > 200:
            raise ValidationError("origin too long (max 200)")
        if len(data.get("destination", "")) > 200:
            raise ValidationError("destination too long (max 200)")
        if len(data.get("road_type", "")) > 50:
            raise ValidationError("road_type too long (max 50)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        """Return fields allowed in update()."""
        return {
            "destination",
            "distance_km",
            "estimated_time_hours",
            "name",
            "notes",
            "origin",
            "road_type",
            "tags",
            "toll_required",
            "vehicle_type_required",
            "waypoints",
        }

    def optimize_route(self, route_id: str, optimization_type: str = "shortest") -> dict:
        """Apply optimization to a route."""
        from .utils import current_timestamp

        with self._guarded_write("optimize_route", route_id) as items:
            route = next((r for r in items if r["id"] == route_id), None)
            if not route:
                raise NotFoundError(f"Route {route_id} not found")
            route["optimization_type"] = optimization_type
            route["updated_at"] = current_timestamp()
        self._audit(
            "optimize_route",
            route_id,
            {"optimization_type": optimization_type},
        )
        return route

    def get_routes_by_origin(self, origin: str) -> list[dict]:
        """Get routes filtered by origin."""
        items = self.list_unbound()
        return [r for r in items if r.get("origin") == origin]

    def calculate_fuel_estimate(self, route_id: str, fuel_rate: float) -> dict:
        """Estimate fuel consumption for a route."""
        items = self.list_unbound()
        route = next((r for r in items if r["id"] == route_id), None)
        if not route:
            from .exceptions import NotFoundError

            raise NotFoundError(f"Route {route_id} not found")
        distance = route.get("distance_km", 0)
        estimated_fuel = distance * fuel_rate
        return {
            "route_id": route_id,
            "distance_km": distance,
            "fuel_rate": fuel_rate,
            "estimated_fuel_liters": estimated_fuel,
        }

    def add_waypoint(self, route_id: str, waypoint: str, position: int = -1) -> dict:
        """Add a waypoint to a route."""
        if len(waypoint) > 200:
            raise ValidationError("waypoint too long (max 200)")
        from .utils import current_timestamp

        with self._guarded_write("add_waypoint", route_id) as items:
            route = next((r for r in items if r["id"] == route_id), None)
            if not route:
                raise NotFoundError(f"Route {route_id} not found")
            waypoints = route.get("waypoints", [])
            if position < 0 or position >= len(waypoints):
                waypoints.append(waypoint)
            else:
                waypoints.insert(position, waypoint)
            route["waypoints"] = waypoints
            route["updated_at"] = current_timestamp()
        self._audit("add_waypoint", route_id, {"waypoint": waypoint, "position": position})
        return route

    def remove_waypoint(self, route_id: str, waypoint: str) -> dict:
        """Remove a waypoint from a route."""
        from .utils import current_timestamp

        with self._guarded_write("remove_waypoint", route_id) as items:
            route = next((r for r in items if r["id"] == route_id), None)
            if not route:
                raise NotFoundError(f"Route {route_id} not found")
            waypoints = route.get("waypoints", [])
            if waypoint not in waypoints:
                raise NotFoundError(f"Waypoint '{waypoint}' not found in route")
            waypoints.remove(waypoint)
            route["waypoints"] = waypoints
            route["updated_at"] = current_timestamp()
        self._audit("remove_waypoint", route_id, {"waypoint": waypoint})
        return route

    def get_routes_by_destination(self, destination: str) -> list[dict]:
        """Get routes filtered by destination."""
        items = self.list_unbound()
        return [r for r in items if r.get("destination") == destination]

    def get_long_routes(self, min_distance: float = 500) -> list[dict]:
        """Get routes exceeding a minimum distance in km."""
        items = self.list_unbound()
        return [r for r in items if r.get("distance_km", 0) >= min_distance]

    def get_toll_routes(self) -> list[dict]:
        """Get routes that require toll payment."""
        items = self.list_unbound()
        return [r for r in items if r.get("toll_required", False)]

    def duplicate_route(self, route_id: str, new_name: str) -> dict:
        """Create a copy of an existing route with a new name."""
        if len(new_name) > 200:
            raise ValidationError("new_name too long (max 200)")
        source = self.get(route_id)
        if not source:
            raise NotFoundError(f"Route {route_id} not found")
        new_data = {k: v for k, v in source.items() if k not in {"id", "created_at", "updated_at"}}
        new_data["name"] = new_name
        return self.create(new_data)

    def reverse_route(self, route_id: str) -> dict:
        """Swap origin and destination and reverse waypoints."""
        from .utils import current_timestamp

        with self._guarded_write("reverse_route", route_id) as items:
            route = next((r for r in items if r["id"] == route_id), None)
            if not route:
                raise NotFoundError(f"Route {route_id} not found")
            origin = route.get("origin", "")
            destination = route.get("destination", "")
            route["origin"] = destination
            route["destination"] = origin
            waypoints = route.get("waypoints", [])
            route["waypoints"] = list(reversed(waypoints))
            route["updated_at"] = current_timestamp()
        self._audit("reverse_route", route_id, {"origin": destination, "destination": origin})
        return route

    def get_route_summary(self) -> dict:
        """Get summary statistics for all routes."""
        items = self.list_unbound()
        total_distance = sum(r.get("distance_km", 0) for r in items)
        toll_count = sum(1 for r in items if r.get("toll_required", False))
        return {
            "total_routes": len(items),
            "total_distance_km": total_distance,
            "avg_distance_km": total_distance / len(items) if items else 0,
            "toll_routes": toll_count,
            "non_toll_routes": len(items) - toll_count,
        }

    def search_routes(self, query: str) -> list[dict]:
        """Search routes by name, origin, or destination."""
        if len(query) > 200:
            raise ValidationError("query too long (max 200)")
        items = self.list_unbound()
        q = query.lower()
        return [
            r
            for r in items
            if q in str(r.get("name", "")).lower()
            or q in str(r.get("origin", "")).lower()
            or q in str(r.get("destination", "")).lower()
        ]

    def set_toll_required(self, route_id: str, toll_required: bool) -> dict:
        """Update toll requirement for a route."""
        from .utils import current_timestamp

        with self._guarded_write("set_toll_required", route_id) as items:
            route = next((r for r in items if r["id"] == route_id), None)
            if not route:
                raise NotFoundError(f"Route {route_id} not found")
            route["toll_required"] = toll_required
            route["updated_at"] = current_timestamp()
        self._audit("set_toll_required", route_id, {"toll_required": toll_required})
        return route
