"""Manager for optimized routes operations."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError


class RouteOptimizationManager(BaseManager):
    """Manage optimized routes."""

    COLLECTION_NAME = "optimized_routes"

    def _validate_data(self, data: dict) -> None:
        """Validate input data before creation."""
        required = {
            "algorithm",
            "optimized_distance_km",
            "original_distance_km",
            "route_id",
        }
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("algorithm", "")) > 100:
            raise ValidationError("algorithm too long (max 100)")
        if len(data.get("constraints", "")) > 500:
            raise ValidationError("constraints too long (max 500)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set:
        """Return fields allowed in update()."""
        return {
            "algorithm",
            "constraints",
            "cost_saved",
            "fuel_saved_liters",
            "notes",
            "optimization_score",
            "optimized_distance_km",
            "original_distance_km",
            "route_id",
            "tags",
            "time_saved_minutes",
            "waypoints_reordered",
        }

    def get_by_route(self, route_id: str) -> list:
        """Get records by route_id."""
        items = self.list_unbound()
        return [i for i in items if i.get("route_id") == route_id]

    def get_best_optimizations(self, min_score: float = 0.8) -> list:
        """Get optimizations above a minimum score."""
        items = self.list_unbound()
        return [
            o for o in items if o.get("optimization_score", 0) >= min_score
        ]

    def recalculate(self, optimization_id: str, new_algorithm: str) -> dict:
        """Recalculate optimization with a different algorithm."""
        from .utils import current_timestamp

        with self._guarded_write("recalculate", optimization_id) as items:
            optimization = next(
                (o for o in items if o["id"] == optimization_id),
                None,
            )
            if not optimization:
                raise NotFoundError(
                    f"Optimization {optimization_id} not found"
                )
            optimization["algorithm"] = new_algorithm
            optimization["updated_at"] = current_timestamp()
        self._audit(
            "recalculate",
            optimization_id,
            {"new_algorithm": new_algorithm},
        )
        return optimization

