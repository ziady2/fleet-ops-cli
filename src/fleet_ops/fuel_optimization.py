"""Fuel optimization strategies and tracking."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FuelOptimizationManager(BaseManager):
    """Fuel optimization strategies and tracking."""

    COLLECTION_NAME = "fuel_optimization"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"baseline_mpg", "optimization_type", "vehicle_id"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("vehicle_id", "")) > 100:
            raise ValidationError("vehicle_id too long (max 100)")
        if len(data.get("optimization_type", "")) > 100:
            raise ValidationError("optimization_type too long (max 100)")
        if len(data.get("fuel_type", "")) > 50:
            raise ValidationError("fuel_type too long (max 50)")

    def _allowed_fields(self) -> set:
        return {
            "aerodynamic_modifications",
            "baseline_mpg",
            "current_mpg",
            "driver_training_completed",
            "fuel_savings_dollars",
            "fuel_savings_gallons",
            "fuel_type",
            "idle_reduction_tech",
            "implementation_cost",
            "measurement_period_days",
            "notes",
            "optimization_type",
            "roi_months",
            "route_optimization_applied",
            "speed_limiter_enabled",
            "tags",
            "target_mpg",
            "tire_pressure_check",
            "vehicle_id",
        }

    def fleet_mpg_improvement(self) -> dict:
        """Analyze MPG improvement across the fleet."""
        items = self.list_unbound()
        total_baseline = 0.0
        total_current = 0.0
        improvements: list[dict] = []
        for item in items:
            baseline = float(item.get("baseline_mpg", 0))
            current = float(item.get("current_mpg", 0))
            if baseline > 0 and current > 0:
                total_baseline += baseline
                total_current += current
                improvement = round((current - baseline) / baseline * 100, 2)
                improvements.append(
                    {
                        "vehicle_id": item.get("vehicle_id", ""),
                        "baseline_mpg": baseline,
                        "current_mpg": current,
                        "improvement_pct": improvement,
                        "optimization_type": item.get("optimization_type", ""),
                    }
                )
        count = len(improvements)
        avg_baseline = round(total_baseline / count, 2) if count > 0 else 0.0
        avg_current = round(total_current / count, 2) if count > 0 else 0.0
        avg_improvement = (
            round(
                (avg_current - avg_baseline) / avg_baseline * 100,
                2,
            )
            if avg_baseline > 0
            else 0.0
        )
        improvements.sort(key=lambda x: x["improvement_pct"], reverse=True)
        return {
            "vehicles_tracked": count,
            "avg_baseline_mpg": avg_baseline,
            "avg_current_mpg": avg_current,
            "avg_improvement_pct": avg_improvement,
            "top_improvers": improvements[:5],
            "needs_attention": [i for i in improvements if i["improvement_pct"] < 0][:5],
        }

    def optimization_roi(self) -> dict:
        """Calculate ROI for fuel optimization strategies."""
        items = self.list_unbound()
        total_savings = 0.0
        total_cost = 0.0
        by_type: dict[str, dict] = {}
        for item in items:
            savings = float(item.get("fuel_savings_dollars", 0))
            cost = float(item.get("implementation_cost", 0))
            otype = item.get("optimization_type", "unknown")
            total_savings += savings
            total_cost += cost
            if otype not in by_type:
                by_type[otype] = {
                    "savings": 0.0,
                    "cost": 0.0,
                    "count": 0,
                }
            by_type[otype]["savings"] += savings
            by_type[otype]["cost"] += cost
            by_type[otype]["count"] += 1
        for data in by_type.values():
            data["roi_pct"] = (
                round(
                    (data["savings"] - data["cost"]) / data["cost"] * 100,
                    1,
                )
                if data["cost"] > 0
                else 0.0
            )
            data["savings"] = round(data["savings"], 2)
            data["cost"] = round(data["cost"], 2)
        overall_roi = (
            round(
                (total_savings - total_cost) / total_cost * 100,
                1,
            )
            if total_cost > 0
            else 0.0
        )
        payback = round(total_cost / (total_savings / 12), 1) if total_savings > 0 else 0.0
        return {
            "total_savings": round(total_savings, 2),
            "total_investment": round(total_cost, 2),
            "net_benefit": round(total_savings - total_cost, 2),
            "overall_roi_pct": overall_roi,
            "by_optimization_type": by_type,
            "payback_months": payback,
        }

    def technology_adoption_rate(self) -> dict:
        """Analyze adoption rate of fuel optimization technologies."""
        items = self.list_unbound()
        total = len(items)
        if total == 0:
            return {"total_vehicles": 0, "technologies": {}}
        tech_fields = [
            "tire_pressure_check",
            "aerodynamic_modifications",
            "speed_limiter_enabled",
            "idle_reduction_tech",
            "route_optimization_applied",
            "driver_training_completed",
        ]
        techs = {t: sum(1 for i in items if i.get(t)) for t in tech_fields}
        adoption_rates = {k: round(v / total * 100, 1) for k, v in techs.items()}
        all_techs = sum(1 for i in items if all(i.get(t) for t in tech_fields))
        lowest = min(adoption_rates, key=lambda k: adoption_rates[k]) if adoption_rates else ""
        return {
            "total_vehicles": total,
            "technology_counts": techs,
            "adoption_rates": adoption_rates,
            "fully_optimized": all_techs,
            "fully_optimized_pct": round(all_techs / total * 100, 1),
            "lowest_adoption": lowest,
        }

    def fuel_savings_forecast(
        self,
        fuel_price_per_gallon: float,
        annual_miles: float,
    ) -> dict:
        """Forecast annual fuel savings based on current improvements."""
        if fuel_price_per_gallon <= 0:
            raise ValidationError("Fuel price must be positive")
        if annual_miles <= 0:
            raise ValidationError("Annual miles must be positive")
        items = self.list_unbound()
        if not items:
            return {"projected_savings": 0.0}
        baselines = [float(i.get("baseline_mpg", 0)) for i in items if float(i.get("baseline_mpg", 0)) > 0]
        currents = [float(i.get("current_mpg", 0)) for i in items if float(i.get("current_mpg", 0)) > 0]
        avg_baseline = sum(baselines) / len(baselines) if baselines else 0.0
        avg_current = sum(currents) / len(currents) if currents else 0.0
        if avg_baseline <= 0 or avg_current <= 0:
            return {
                "projected_savings": 0.0,
                "error": "insufficient data",
            }
        gallons_baseline = annual_miles / avg_baseline
        gallons_optimized = annual_miles / avg_current
        gallons_saved = gallons_baseline - gallons_optimized
        dollar_savings = round(gallons_saved * fuel_price_per_gallon, 2)
        return {
            "avg_baseline_mpg": round(avg_baseline, 2),
            "avg_current_mpg": round(avg_current, 2),
            "annual_miles": annual_miles,
            "fuel_price": fuel_price_per_gallon,
            "gallons_saved_annually": round(gallons_saved, 1),
            "projected_annual_savings": dollar_savings,
            "projected_monthly_savings": round(dollar_savings / 12, 2),
        }

    def set_target_mpg(self, optimization_id: str, target_mpg: float) -> dict:
        """Set a target MPG for a vehicle optimization plan."""
        if target_mpg <= 0:
            raise ValidationError("Target MPG must be positive")
        with self._guarded_write("set_target_mpg", optimization_id) as items:
            item = next(
                (i for i in items if i["id"] == optimization_id),
                None,
            )
            if not item:
                raise NotFoundError(f"Optimization {optimization_id} not found")
            item["target_mpg"] = target_mpg
            item["updated_at"] = current_timestamp()
        self._audit(
            "set_target_mpg",
            optimization_id,
            {"target_mpg": target_mpg},
        )
        return item
