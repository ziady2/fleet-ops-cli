"""Manager for optimized routes operations."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .validators import sanitize_text


class RouteOptimizationManager(BaseManager):
    """Manage optimized routes."""

    COLLECTION_NAME = "optimized_routes"

    def _validate_data(self, data: dict) -> None:
        """Validate input data before creation."""
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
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

    def _allowed_fields(self) -> set[str]:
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

    def get_by_route(self, route_id: str) -> list[dict]:
        """Get records by route_id."""
        items = self.list_unbound()
        return [i for i in items if i.get("route_id") == route_id]

    def get_best_optimizations(self, min_score: float = 0.8) -> list[dict]:
        """Get optimizations above a minimum score."""
        items = self.list_unbound()
        return [o for o in items if o.get("optimization_score", 0) >= min_score]

    def recalculate(self, optimization_id: str, new_algorithm: str) -> dict:
        """Recalculate optimization with a different algorithm."""
        from .utils import current_timestamp

        with self._guarded_write("recalculate", optimization_id) as items:
            optimization = next(
                (o for o in items if o["id"] == optimization_id),
                None,
            )
            if not optimization:
                raise NotFoundError(f"Optimization {optimization_id} not found")
            optimization["algorithm"] = new_algorithm
            optimization["updated_at"] = current_timestamp()
        self._audit(
            "recalculate",
            optimization_id,
            {"new_algorithm": new_algorithm},
        )
        return optimization

    def archive_record(self, record_id: str, reason: str = "") -> dict:
        """Archive a record by marking it as archived."""
        if len(reason) > 500:
            raise ValidationError("reason too long (max 500)")
        from .utils import current_timestamp

        with self._guarded_write("archive", record_id) as items:
            record = next((r for r in items if r["id"] == record_id), None)
            if not record:
                raise NotFoundError(f"Record {record_id} not found")
            record["archived"] = True
            record["archived_at"] = current_timestamp()
            record["archive_reason"] = reason
            record["updated_at"] = current_timestamp()
        self._audit("archive", record_id, {"reason": reason})
        return record

    def restore_record(self, record_id: str) -> dict:
        """Restore a previously archived record."""
        from .utils import current_timestamp

        with self._guarded_write("restore", record_id) as items:
            record = next((r for r in items if r["id"] == record_id), None)
            if not record:
                raise NotFoundError(f"Record {record_id} not found")
            if not record.get("archived"):
                raise ValidationError(f"Record {record_id} is not archived")
            record["archived"] = False
            record.pop("archived_at", None)
            record.pop("archive_reason", None)
            record["updated_at"] = current_timestamp()
        self._audit("restore", record_id, {})
        return record

    def get_active_records(self) -> list[dict]:
        """Get all non-archived records."""
        items = self.list_unbound()
        return [r for r in items if not r.get("archived", False)]

    def get_archived_records(self) -> list[dict]:
        """Get all archived records."""
        items = self.list_unbound()
        return [r for r in items if r.get("archived", False)]

    def get_summary(self) -> dict:
        """Get summary statistics for all records."""
        items = self.list_unbound()
        active = [r for r in items if not r.get("archived", False)]
        archived = [r for r in items if r.get("archived", False)]
        all_tags: dict[str, int] = {}
        for item in items:
            for tag in item.get("tags", []):
                all_tags[tag] = all_tags.get(tag, 0) + 1
        return {
            "total_records": len(items),
            "active_records": len(active),
            "archived_records": len(archived),
            "top_tags": dict(sorted(all_tags.items(), key=lambda x: x[1], reverse=True)[:10]),
        }

    def bulk_archive(self, record_ids: list[str], reason: str = "") -> dict:
        """Archive multiple records at once."""
        if len(reason) > 500:
            raise ValidationError("reason too long (max 500)")
        archived: list[str] = []
        errors: list[dict] = []
        for rid in record_ids:
            try:
                self.archive_record(rid, reason)
                archived.append(rid)
            except (NotFoundError, ValidationError) as exc:
                errors.append({"id": rid, "error": str(exc)})
        return {"archived": archived, "errors": errors}

    def get_by_priority(self, priority: str) -> list[dict]:
        """Get records filtered by priority level."""
        items = self.list_unbound()
        return [r for r in items if r.get("priority") == priority]

    def get_high_priority(self) -> list[dict]:
        """Get records with high or critical priority."""
        items = self.list_unbound()
        return [r for r in items if r.get("priority") in ("high", "critical")]

    def count_by_field(self, field: str) -> dict[str, int]:
        """Count records grouped by a field value."""
        items = self.list_unbound()
        counts: dict[str, int] = {}
        for item in items:
            val = str(item.get(field, "unknown"))
            counts[val] = counts.get(val, 0) + 1
        return counts

    def get_recent(self, limit: int = 20) -> list[dict]:
        """Get the most recently created records."""
        items = self.list_unbound()
        sorted_items = sorted(items, key=lambda x: x.get("created_at", ""), reverse=True)
        return sorted_items[:limit]

    def get_modified_since(self, since_date: str) -> list[dict]:
        """Get records modified after the given date."""
        items = self.list_unbound()
        return [r for r in items if r.get("updated_at", "") >= since_date]

    def optimize_stops_order(self, route_id: str) -> dict:
        """Optimize stop order using nearest-neighbor heuristic."""
        import math

        routes = self.list_unbound()
        route = next((r for r in routes if r["id"] == route_id), None)
        if not route:
            raise NotFoundError(f"Route {route_id} not found")
        stops = route.get("stops", [])
        if len(stops) < 2:
            return {"route_id": route_id, "status": "too_few_stops"}
        unvisited = list(range(len(stops)))
        current = 0
        order = [current]
        unvisited.remove(current)
        total_distance = 0.0
        while unvisited:
            nearest = min(
                unvisited,
                key=lambda i: math.hypot(
                    stops[i].get("lat", 0) - stops[current].get("lat", 0),
                    stops[i].get("lon", 0) - stops[current].get("lon", 0),
                ),
            )
            dist = (
                math.hypot(
                    stops[nearest].get("lat", 0) - stops[current].get("lat", 0),
                    stops[nearest].get("lon", 0) - stops[current].get("lon", 0),
                )
                * 111
            )
            total_distance += dist
            current = nearest
            order.append(current)
            unvisited.remove(current)
        original_distance = sum(
            math.hypot(
                stops[i + 1].get("lat", 0) - stops[i].get("lat", 0),
                stops[i + 1].get("lon", 0) - stops[i].get("lon", 0),
            )
            * 111
            for i in range(len(stops) - 1)
        )
        savings = max(0, original_distance - total_distance)
        return {
            "route_id": route_id,
            "stop_count": len(stops),
            "optimized_order": order,
            "original_distance_km": round(original_distance, 2),
            "optimized_distance_km": round(total_distance, 2),
            "savings_km": round(savings, 2),
            "improvement_pct": round(savings / max(original_distance, 1) * 100, 1),
        }

    def deadhead_analysis(self) -> dict:
        """Analyze deadhead (empty) miles across routes."""
        records = self.list_unbound()
        total_miles = sum(r.get("total_miles", 0) for r in records)
        loaded_miles = sum(r.get("loaded_miles", 0) for r in records)
        deadhead = total_miles - loaded_miles
        return {
            "total_routes": len(records),
            "total_miles": round(total_miles, 1),
            "loaded_miles": round(loaded_miles, 1),
            "deadhead_miles": round(max(0, deadhead), 1),
            "deadhead_pct": round(max(0, deadhead) / max(total_miles, 1) * 100, 1),
            "efficiency_target": "met" if deadhead / max(total_miles, 1) < 0.15 else "not_met",
        }

    def fuel_savings_potential(
        self, current_mpg: float = 6.0, target_mpg: float = 7.0, fuel_price: float = 3.80
    ) -> dict:
        """Calculate potential fuel savings from route optimization."""
        if current_mpg <= 0 or target_mpg <= 0:
            raise ValidationError("MPG values must be positive")
        records = self.list_unbound()
        total_miles = sum(r.get("total_miles", 0) for r in records)
        current_gallons = total_miles / current_mpg
        target_gallons = total_miles / target_mpg
        savings_gallons = current_gallons - target_gallons
        savings_cost = savings_gallons * fuel_price
        return {
            "total_miles": round(total_miles, 1),
            "current_mpg": current_mpg,
            "target_mpg": target_mpg,
            "current_gallons": round(current_gallons, 1),
            "target_gallons": round(target_gallons, 1),
            "savings_gallons": round(savings_gallons, 1),
            "savings_cost": round(savings_cost, 2),
            "annual_savings_estimate": round(savings_cost * 12, 2),
        }
