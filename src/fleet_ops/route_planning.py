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

    def _allowed_fields(self) -> set:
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

    def optimize_route(
        self, route_id: str, optimization_type: str = "shortest"
    ) -> dict:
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

    def get_routes_by_origin(self, origin: str) -> list:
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

