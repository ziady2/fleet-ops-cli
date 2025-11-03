"""Fleet domain module: FleetRouteProfitabilityManager."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetRouteProfitabilityManager(BaseManager):
    """Manager for fleet route profitability analysis."""

    COLLECTION_NAME = "fleet_route_profitability"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"route_name", "origin", "destination", "distance_km"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("route_name", "")) > 200:
            raise ValidationError("route_name too long (max 200)")
        if len(data.get("origin", "")) > 200:
            raise ValidationError("origin too long (max 200)")
        if len(data.get("destination", "")) > 200:
            raise ValidationError("destination too long (max 200)")
        dist = data.get("distance_km", 0)
        if not isinstance(dist, (int, float)) or dist <= 0:
            raise ValidationError("distance_km must be positive")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        return {
            "route_name",
            "origin",
            "destination",
            "distance_km",
            "revenue",
            "fuel_cost",
            "toll_cost",
            "labor_cost",
            "maintenance_cost",
            "insurance_cost",
            "trip_count",
            "avg_duration_hours",
            "vehicle_id",
            "notes",
            "tags",
        }

    def calculate_route_profit(self, route_id: str) -> dict:
        """Calculate profit, margin, and cost-per-km for a route."""
        item = self.get(route_id)
        if not item:
            raise NotFoundError(f"Route {route_id} not found")
        revenue = item.get("revenue", 0) if isinstance(item.get("revenue"), (int, float)) else 0
        fuel = item.get("fuel_cost", 0) if isinstance(item.get("fuel_cost"), (int, float)) else 0
        toll = item.get("toll_cost", 0) if isinstance(item.get("toll_cost"), (int, float)) else 0
        labor = item.get("labor_cost", 0) if isinstance(item.get("labor_cost"), (int, float)) else 0
        maint = item.get("maintenance_cost", 0) if isinstance(item.get("maintenance_cost"), (int, float)) else 0
        ins = item.get("insurance_cost", 0) if isinstance(item.get("insurance_cost"), (int, float)) else 0
        total_cost = fuel + toll + labor + maint + ins
        profit = revenue - total_cost
        margin = (profit / revenue * 100) if revenue > 0 else 0.0
        dist = item.get("distance_km", 1)
        cost_per_km = total_cost / dist if isinstance(dist, (int, float)) and dist > 0 else 0
        revenue_per_km = revenue / dist if isinstance(dist, (int, float)) and dist > 0 else 0
        return {
            "route_id": route_id,
            "revenue": round(revenue, 2),
            "total_cost": round(total_cost, 2),
            "profit": round(profit, 2),
            "margin_pct": round(margin, 2),
            "cost_per_km": round(cost_per_km, 4),
            "revenue_per_km": round(revenue_per_km, 4),
            "cost_breakdown": {
                "fuel": round(fuel, 2),
                "toll": round(toll, 2),
                "labor": round(labor, 2),
                "maintenance": round(maint, 2),
                "insurance": round(ins, 2),
            },
        }

    def rank_routes_by_profitability(self) -> list[dict]:
        """Rank all routes by profit margin, highest first."""
        items = self.list_unbound()
        rankings = []
        for item in items:
            rev = item.get("revenue", 0) if isinstance(item.get("revenue"), (int, float)) else 0
            costs = sum(
                item.get(k, 0)
                for k in ("fuel_cost", "toll_cost", "labor_cost", "maintenance_cost", "insurance_cost")
                if isinstance(item.get(k), (int, float))
            )
            profit = rev - costs
            margin = (profit / rev * 100) if rev > 0 else 0.0
            rankings.append(
                {
                    "route_id": item["id"],
                    "route_name": item.get("route_name", ""),
                    "profit": round(profit, 2),
                    "margin_pct": round(margin, 2),
                }
            )
        rankings.sort(key=lambda x: x["margin_pct"], reverse=True)
        for idx, r in enumerate(rankings):
            r["rank"] = idx + 1
        return rankings

    def get_unprofitable_routes(self) -> list[dict]:
        """Routes with negative profit."""
        items = self.list_unbound()
        result = []
        for item in items:
            rev = item.get("revenue", 0) if isinstance(item.get("revenue"), (int, float)) else 0
            costs = sum(
                item.get(k, 0)
                for k in ("fuel_cost", "toll_cost", "labor_cost", "maintenance_cost", "insurance_cost")
                if isinstance(item.get(k), (int, float))
            )
            if costs > rev:
                result.append(item)
        return result

    def update_financials(self, route_id: str, revenue: float, fuel_cost: float) -> dict:
        if revenue < 0:
            raise ValidationError("Revenue cannot be negative")
        if fuel_cost < 0:
            raise ValidationError("Fuel cost cannot be negative")
        with self._guarded_write("update_financials", route_id) as items:
            item = next((i for i in items if i["id"] == route_id), None)
            if not item:
                raise NotFoundError(f"Route {route_id} not found")
            item["revenue"] = revenue
            item["fuel_cost"] = fuel_cost
            item["updated_at"] = current_timestamp()
        self._audit("update_financials", route_id, {"revenue": revenue, "fuel_cost": fuel_cost})
        return item
