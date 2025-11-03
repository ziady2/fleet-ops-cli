"""Fleet seasonal planning and demand forecasting."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetSeasonalPlanningManager(BaseManager):
    """Fleet seasonal planning and resource allocation."""

    COLLECTION_NAME = "fleet_seasonal_planning"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"season", "region", "planning_year"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("season", "")) > 50:
            raise ValidationError("season too long (max 50)")
        if len(data.get("region", "")) > 200:
            raise ValidationError("region too long (max 200)")
        if len(data.get("planning_year", "")) > 10:
            raise ValidationError("planning_year too long (max 10)")

    def _allowed_fields(self) -> set:
        return {
            "actual_demand",
            "budget_allocated",
            "contingency_plan",
            "demand_forecast",
            "extra_drivers_needed",
            "extra_vehicles_needed",
            "notes",
            "peak_period_start",
            "peak_period_end",
            "planning_year",
            "region",
            "revenue_forecast",
            "season",
            "tags",
            "weather_risk_factor",
        }

    def demand_overview(self) -> dict:
        """Overview of seasonal demand forecasts."""
        items = self.list_unbound()
        by_season: dict[str, dict] = {}
        total_forecast = 0.0
        total_actual = 0.0
        for item in items:
            season = item.get("season", "unknown")
            forecast = float(item.get("demand_forecast", 0))
            actual = float(item.get("actual_demand", 0))
            total_forecast += forecast
            total_actual += actual
            if season not in by_season:
                by_season[season] = {"forecast": 0.0, "actual": 0.0, "count": 0}
            by_season[season]["forecast"] += forecast
            by_season[season]["actual"] += actual
            by_season[season]["count"] += 1
        result: list[dict] = []
        for season, data in by_season.items():
            accuracy = round(data["actual"] / data["forecast"] * 100, 1) if data["forecast"] > 0 else 0.0
            result.append(
                {
                    "season": season,
                    "total_forecast": round(data["forecast"], 1),
                    "total_actual": round(data["actual"], 1),
                    "accuracy_pct": accuracy,
                }
            )
        return {
            "total_forecast": round(total_forecast, 1),
            "total_actual": round(total_actual, 1),
            "by_season": result,
        }

    def resource_needs(self) -> dict:
        """Analyze additional resource needs by season."""
        items = self.list_unbound()
        total_extra_vehicles = 0
        total_extra_drivers = 0
        by_region: dict[str, dict] = {}
        for item in items:
            vehicles = int(item.get("extra_vehicles_needed", 0))
            drivers = int(item.get("extra_drivers_needed", 0))
            region = item.get("region", "unknown")
            total_extra_vehicles += vehicles
            total_extra_drivers += drivers
            if region not in by_region:
                by_region[region] = {"vehicles": 0, "drivers": 0}
            by_region[region]["vehicles"] += vehicles
            by_region[region]["drivers"] += drivers
        result: list[dict] = []
        for region, data in by_region.items():
            result.append(
                {
                    "region": region,
                    "extra_vehicles": data["vehicles"],
                    "extra_drivers": data["drivers"],
                }
            )
        return {
            "total_extra_vehicles": total_extra_vehicles,
            "total_extra_drivers": total_extra_drivers,
            "by_region": result,
        }

    def budget_analysis(self) -> dict:
        """Analyze seasonal budget allocation."""
        items = self.list_unbound()
        total_budget = 0.0
        total_revenue = 0.0
        by_season: dict[str, dict] = {}
        for item in items:
            budget = float(item.get("budget_allocated", 0))
            revenue = float(item.get("revenue_forecast", 0))
            season = item.get("season", "unknown")
            total_budget += budget
            total_revenue += revenue
            if season not in by_season:
                by_season[season] = {"budget": 0.0, "revenue": 0.0}
            by_season[season]["budget"] += budget
            by_season[season]["revenue"] += revenue
        result: list[dict] = []
        for season, data in by_season.items():
            roi = round((data["revenue"] - data["budget"]) / data["budget"] * 100, 1) if data["budget"] > 0 else 0.0
            result.append(
                {
                    "season": season,
                    "budget": round(data["budget"], 2),
                    "revenue_forecast": round(data["revenue"], 2),
                    "roi_pct": roi,
                }
            )
        return {
            "total_budget": round(total_budget, 2),
            "total_revenue_forecast": round(total_revenue, 2),
            "by_season": result,
        }

    def weather_risk(self) -> dict:
        """Analyze weather risk factors by region."""
        items = self.list_unbound()
        by_region: dict[str, list[float]] = {}
        for item in items:
            region = item.get("region", "unknown")
            risk = float(item.get("weather_risk_factor", 0))
            if risk > 0:
                if region not in by_region:
                    by_region[region] = []
                by_region[region].append(risk)
        result: list[dict] = []
        for region, risks in by_region.items():
            result.append(
                {
                    "region": region,
                    "avg_risk_factor": round(sum(risks) / len(risks), 2),
                    "max_risk_factor": round(max(risks), 2),
                }
            )
        result.sort(key=lambda x: x["avg_risk_factor"], reverse=True)
        return {"weather_risk_by_region": result}

    def update_actual_demand(self, record_id: str, actual: float) -> dict:
        """Update actual demand for a seasonal plan."""
        if actual < 0:
            raise ValidationError("Actual demand cannot be negative")
        with self._guarded_write("update_actual_demand", record_id) as items:
            item = next((i for i in items if i["id"] == record_id), None)
            if not item:
                raise NotFoundError(f"Plan {record_id} not found")
            item["actual_demand"] = actual
            item["updated_at"] = current_timestamp()
        self._audit("update_actual_demand", record_id, {"actual": actual})
        return item
