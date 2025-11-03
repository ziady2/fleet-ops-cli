"""Fleet domain module: FleetBreakEvenAnalysisManager."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetBreakEvenAnalysisManager(BaseManager):
    """Manager for fleet break-even analysis, fixed vs variable cost modeling."""

    COLLECTION_NAME = "fleet_break_even_analysis"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {
            "scenario_name",
            "fixed_costs_monthly",
            "variable_cost_per_trip",
            "revenue_per_trip",
            "fleet_size",
        }
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("scenario_name", "")) > 200:
            raise ValidationError("scenario_name too long (max 200)")
        fc = data.get("fixed_costs_monthly", 0)
        if not isinstance(fc, (int, float)) or fc < 0:
            raise ValidationError("fixed_costs_monthly cannot be negative")
        vc = data.get("variable_cost_per_trip", 0)
        if not isinstance(vc, (int, float)) or vc < 0:
            raise ValidationError("variable_cost_per_trip cannot be negative")
        rev = data.get("revenue_per_trip", 0)
        if not isinstance(rev, (int, float)) or rev <= 0:
            raise ValidationError("revenue_per_trip must be positive")
        fs = data.get("fleet_size", 0)
        if not isinstance(fs, (int, float)) or fs <= 0:
            raise ValidationError("fleet_size must be positive")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        return {
            "scenario_name",
            "fixed_costs_monthly",
            "variable_cost_per_trip",
            "revenue_per_trip",
            "fleet_size",
            "avg_trips_per_vehicle_monthly",
            "insurance_monthly",
            "lease_monthly",
            "admin_monthly",
            "fuel_cost_per_trip",
            "maintenance_cost_per_trip",
            "driver_cost_per_trip",
            "toll_cost_per_trip",
            "target_profit_monthly",
            "notes",
            "tags",
        }

    def calculate_break_even(self, scenario_id: str) -> dict:
        """Calculate break-even point in trips and revenue."""
        item = self.get(scenario_id)
        if not item:
            raise NotFoundError(f"Scenario {scenario_id} not found")
        fixed_monthly = item.get("fixed_costs_monthly", 0)
        var_per_trip = item.get("variable_cost_per_trip", 0)
        rev_per_trip = item.get("revenue_per_trip", 0)
        fleet_size = item.get("fleet_size", 1)
        insurance = item.get("insurance_monthly", 0)
        lease = item.get("lease_monthly", 0)
        admin = item.get("admin_monthly", 0)
        fuel = item.get("fuel_cost_per_trip", 0)
        maint = item.get("maintenance_cost_per_trip", 0)
        driver = item.get("driver_cost_per_trip", 0)
        toll = item.get("toll_cost_per_trip", 0)
        target_profit = item.get("target_profit_monthly", 0)
        for name in [
            "fixed_monthly",
            "var_per_trip",
            "rev_per_trip",
            "fleet_size",
            "insurance",
            "lease",
            "admin",
            "fuel",
            "maint",
            "driver",
            "toll",
            "target_profit",
        ]:
            val = locals()[name]
            if not isinstance(val, (int, float)):
                locals()[name] = 0
        if not isinstance(fixed_monthly, (int, float)):
            fixed_monthly = 0
        if not isinstance(var_per_trip, (int, float)):
            var_per_trip = 0
        if not isinstance(rev_per_trip, (int, float)) or rev_per_trip <= 0:
            return {"scenario_id": scenario_id, "error": "Invalid revenue per trip"}
        if not isinstance(fleet_size, (int, float)) or fleet_size <= 0:
            fleet_size = 1
        if not isinstance(insurance, (int, float)):
            insurance = 0
        if not isinstance(lease, (int, float)):
            lease = 0
        if not isinstance(admin, (int, float)):
            admin = 0
        if not isinstance(fuel, (int, float)):
            fuel = 0
        if not isinstance(maint, (int, float)):
            maint = 0
        if not isinstance(driver, (int, float)):
            driver = 0
        if not isinstance(toll, (int, float)):
            toll = 0
        if not isinstance(target_profit, (int, float)):
            target_profit = 0
        total_fixed = fixed_monthly + insurance + lease + admin
        total_var_per_trip = var_per_trip + fuel + maint + driver + toll
        contribution_margin = rev_per_trip - total_var_per_trip
        if contribution_margin <= 0:
            return {
                "scenario_id": scenario_id,
                "error": "Negative contribution margin — cannot break even",
                "contribution_margin": round(contribution_margin, 2),
                "revenue_per_trip": round(rev_per_trip, 2),
                "total_variable_per_trip": round(total_var_per_trip, 2),
            }
        be_trips = total_fixed / contribution_margin
        be_revenue = be_trips * rev_per_trip
        be_trips_with_target = (total_fixed + target_profit) / contribution_margin
        cm_ratio = (contribution_margin / rev_per_trip) * 100
        be_trips_per_vehicle = be_trips / fleet_size
        operating_leverage = total_fixed / (total_fixed + total_var_per_trip * be_trips) if be_trips > 0 else 0
        avg_trips = item.get("avg_trips_per_vehicle_monthly", 0)
        if not isinstance(avg_trips, (int, float)):
            avg_trips = 0
        actual_trips = avg_trips * fleet_size
        margin_of_safety_trips = actual_trips - be_trips if actual_trips > 0 else 0
        margin_of_safety_pct = (margin_of_safety_trips / actual_trips * 100) if actual_trips > 0 else 0
        actual_revenue = actual_trips * rev_per_trip
        actual_total_cost = total_fixed + (total_var_per_trip * actual_trips)
        actual_profit = actual_revenue - actual_total_cost
        return {
            "scenario_id": scenario_id,
            "total_fixed_costs": round(total_fixed, 2),
            "total_variable_per_trip": round(total_var_per_trip, 2),
            "contribution_margin_per_trip": round(contribution_margin, 2),
            "contribution_margin_ratio_pct": round(cm_ratio, 2),
            "break_even_trips": round(be_trips, 1),
            "break_even_revenue": round(be_revenue, 2),
            "break_even_trips_per_vehicle": round(be_trips_per_vehicle, 1),
            "target_profit_trips": round(be_trips_with_target, 1),
            "operating_leverage": round(operating_leverage, 4),
            "actual_monthly_trips": round(actual_trips, 0),
            "margin_of_safety_trips": round(margin_of_safety_trips, 1),
            "margin_of_safety_pct": round(margin_of_safety_pct, 2),
            "estimated_monthly_profit": round(actual_profit, 2),
        }

    def sensitivity_analysis(self, scenario_id: str) -> list[dict]:
        """Analyze how break-even changes with +-10/20/30% revenue changes."""
        item = self.get(scenario_id)
        if not item:
            raise NotFoundError(f"Scenario {scenario_id} not found")
        fixed = item.get("fixed_costs_monthly", 0)
        var_per = item.get("variable_cost_per_trip", 0)
        rev_per = item.get("revenue_per_trip", 0)
        insurance = item.get("insurance_monthly", 0)
        lease = item.get("lease_monthly", 0)
        admin = item.get("admin_monthly", 0)
        fuel = item.get("fuel_cost_per_trip", 0)
        maint = item.get("maintenance_cost_per_trip", 0)
        driver = item.get("driver_cost_per_trip", 0)
        toll = item.get("toll_cost_per_trip", 0)
        for name in ["fixed", "var_per", "rev_per", "insurance", "lease", "admin", "fuel", "maint", "driver", "toll"]:
            val = locals()[name]
            if not isinstance(val, (int, float)):
                locals()[name] = 0
        if not isinstance(fixed, (int, float)):
            fixed = 0
        if not isinstance(var_per, (int, float)):
            var_per = 0
        if not isinstance(rev_per, (int, float)):
            rev_per = 0
        if not isinstance(insurance, (int, float)):
            insurance = 0
        if not isinstance(lease, (int, float)):
            lease = 0
        if not isinstance(admin, (int, float)):
            admin = 0
        if not isinstance(fuel, (int, float)):
            fuel = 0
        if not isinstance(maint, (int, float)):
            maint = 0
        if not isinstance(driver, (int, float)):
            driver = 0
        if not isinstance(toll, (int, float)):
            toll = 0
        total_fixed = fixed + insurance + lease + admin
        total_var = var_per + fuel + maint + driver + toll
        results = []
        for pct_change in [-30, -20, -10, 0, 10, 20, 30]:
            adjusted_rev = rev_per * (1 + pct_change / 100)
            cm = adjusted_rev - total_var
            if cm > 0:
                be = total_fixed / cm
            else:
                be = -1
            results.append(
                {
                    "revenue_change_pct": pct_change,
                    "adjusted_revenue_per_trip": round(adjusted_rev, 2),
                    "contribution_margin": round(cm, 2),
                    "break_even_trips": round(be, 1) if be > 0 else "impossible",
                }
            )
        return results

    def compare_scenarios(self) -> list[dict]:
        """Compare all scenarios by break-even efficiency."""
        items = self.list_unbound()
        comparisons = []
        for item in items:
            fixed = item.get("fixed_costs_monthly", 0)
            var_per = item.get("variable_cost_per_trip", 0)
            rev_per = item.get("revenue_per_trip", 0)
            insurance = item.get("insurance_monthly", 0)
            lease = item.get("lease_monthly", 0)
            admin = item.get("admin_monthly", 0)
            if not isinstance(fixed, (int, float)):
                continue
            if not isinstance(var_per, (int, float)):
                var_per = 0
            if not isinstance(rev_per, (int, float)) or rev_per <= 0:
                continue
            if not isinstance(insurance, (int, float)):
                insurance = 0
            if not isinstance(lease, (int, float)):
                lease = 0
            if not isinstance(admin, (int, float)):
                admin = 0
            total_fixed = fixed + insurance + lease + admin
            cm = rev_per - var_per
            if cm <= 0:
                continue
            be = total_fixed / cm
            comparisons.append(
                {
                    "scenario_id": item["id"],
                    "scenario_name": item.get("scenario_name", ""),
                    "break_even_trips": round(be, 1),
                    "contribution_margin": round(cm, 2),
                }
            )
        comparisons.sort(key=lambda x: x["break_even_trips"])
        return comparisons

    def update_costs(self, scenario_id: str, fixed_costs: float, variable_cost: float) -> dict:
        if fixed_costs < 0:
            raise ValidationError("Fixed costs cannot be negative")
        if variable_cost < 0:
            raise ValidationError("Variable cost cannot be negative")
        with self._guarded_write("update_costs", scenario_id) as items:
            item = next((i for i in items if i["id"] == scenario_id), None)
            if not item:
                raise NotFoundError(f"Scenario {scenario_id} not found")
            item["fixed_costs_monthly"] = fixed_costs
            item["variable_cost_per_trip"] = variable_cost
            item["updated_at"] = current_timestamp()
        self._audit(
            "update_costs",
            scenario_id,
            {
                "fixed_costs_monthly": fixed_costs,
                "variable_cost_per_trip": variable_cost,
            },
        )
        return item
