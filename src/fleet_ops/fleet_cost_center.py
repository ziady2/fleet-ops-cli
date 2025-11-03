"""Fleet cost center allocation and tracking."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetCostCenterManager(BaseManager):
    """Fleet cost center allocation and expense tracking."""

    COLLECTION_NAME = "fleet_cost_centers"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"cost_center_id", "department", "budget_period"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("cost_center_id", "")) > 100:
            raise ValidationError("cost_center_id too long (max 100)")
        if len(data.get("department", "")) > 200:
            raise ValidationError("department too long (max 200)")
        if len(data.get("budget_period", "")) > 50:
            raise ValidationError("budget_period too long (max 50)")

    def _allowed_fields(self) -> set:
        return {
            "actual_spend",
            "allocated_budget",
            "budget_period",
            "cost_center_id",
            "department",
            "expense_category",
            "fuel_cost",
            "insurance_cost",
            "labor_cost",
            "maintenance_cost",
            "notes",
            "overhead_cost",
            "revenue_generated",
            "tags",
            "toll_cost",
            "vehicle_count",
        }

    def budget_vs_actual(self) -> dict:
        """Compare budgeted vs actual spending."""
        items = self.list_unbound()
        total_budget = 0.0
        total_actual = 0.0
        over_budget: list[dict] = []
        under_budget: list[dict] = []
        for item in items:
            budget = float(item.get("allocated_budget", 0))
            actual = float(item.get("actual_spend", 0))
            total_budget += budget
            total_actual += actual
            variance = round(actual - budget, 2)
            entry = {
                "cost_center": item.get("cost_center_id", ""),
                "department": item.get("department", ""),
                "budget": round(budget, 2),
                "actual": round(actual, 2),
                "variance": variance,
                "variance_pct": (round(variance / budget * 100, 1) if budget > 0 else 0.0),
            }
            if variance > 0:
                over_budget.append(entry)
            else:
                under_budget.append(entry)
        over_budget.sort(key=lambda x: x["variance"], reverse=True)
        return {
            "total_budget": round(total_budget, 2),
            "total_actual": round(total_actual, 2),
            "total_variance": round(total_actual - total_budget, 2),
            "over_budget_count": len(over_budget),
            "under_budget_count": len(under_budget),
            "top_over_budget": over_budget[:5],
        }

    def cost_breakdown(self) -> dict:
        """Break down fleet costs by category."""
        items = self.list_unbound()
        totals = {
            "fuel": 0.0,
            "maintenance": 0.0,
            "labor": 0.0,
            "insurance": 0.0,
            "toll": 0.0,
            "overhead": 0.0,
        }
        for item in items:
            totals["fuel"] += float(item.get("fuel_cost", 0))
            totals["maintenance"] += float(item.get("maintenance_cost", 0))
            totals["labor"] += float(item.get("labor_cost", 0))
            totals["insurance"] += float(item.get("insurance_cost", 0))
            totals["toll"] += float(item.get("toll_cost", 0))
            totals["overhead"] += float(item.get("overhead_cost", 0))
        grand_total = sum(totals.values())
        breakdown: list[dict] = []
        for category, amount in totals.items():
            breakdown.append(
                {
                    "category": category,
                    "amount": round(amount, 2),
                    "pct_of_total": (round(amount / grand_total * 100, 1) if grand_total > 0 else 0.0),
                }
            )
        breakdown.sort(key=lambda x: x["amount"], reverse=True)
        return {
            "grand_total": round(grand_total, 2),
            "breakdown": breakdown,
        }

    def department_profitability(self) -> dict:
        """Analyze profitability by department."""
        items = self.list_unbound()
        by_dept: dict[str, dict] = {}
        for item in items:
            dept = item.get("department", "unknown")
            revenue = float(item.get("revenue_generated", 0))
            spend = float(item.get("actual_spend", 0))
            vehicles = int(item.get("vehicle_count", 0))
            if dept not in by_dept:
                by_dept[dept] = {
                    "revenue": 0.0,
                    "spend": 0.0,
                    "vehicles": 0,
                }
            by_dept[dept]["revenue"] += revenue
            by_dept[dept]["spend"] += spend
            by_dept[dept]["vehicles"] += vehicles
        result: list[dict] = []
        for dept, data in by_dept.items():
            profit = round(data["revenue"] - data["spend"], 2)
            margin = round(profit / data["revenue"] * 100, 1) if data["revenue"] > 0 else 0.0
            result.append(
                {
                    "department": dept,
                    "revenue": round(data["revenue"], 2),
                    "spend": round(data["spend"], 2),
                    "profit": profit,
                    "margin_pct": margin,
                    "vehicles": data["vehicles"],
                }
            )
        result.sort(key=lambda x: x["profit"], reverse=True)
        return {"departments": result}

    def cost_per_vehicle(self) -> dict:
        """Calculate cost per vehicle by department."""
        items = self.list_unbound()
        by_dept: dict[str, dict] = {}
        for item in items:
            dept = item.get("department", "unknown")
            spend = float(item.get("actual_spend", 0))
            vehicles = int(item.get("vehicle_count", 0))
            if dept not in by_dept:
                by_dept[dept] = {"spend": 0.0, "vehicles": 0}
            by_dept[dept]["spend"] += spend
            by_dept[dept]["vehicles"] += vehicles
        result: list[dict] = []
        for dept, data in by_dept.items():
            cpv = round(data["spend"] / data["vehicles"], 2) if data["vehicles"] > 0 else 0.0
            result.append(
                {
                    "department": dept,
                    "total_spend": round(data["spend"], 2),
                    "vehicles": data["vehicles"],
                    "cost_per_vehicle": cpv,
                }
            )
        result.sort(key=lambda x: x["cost_per_vehicle"], reverse=True)
        return {"cost_per_vehicle": result}

    def adjust_budget(self, record_id: str, new_budget: float) -> dict:
        """Adjust allocated budget for a cost center."""
        if new_budget < 0:
            raise ValidationError("Budget cannot be negative")
        with self._guarded_write("adjust_budget", record_id) as items:
            item = next((i for i in items if i["id"] == record_id), None)
            if not item:
                raise NotFoundError(f"Cost center {record_id} not found")
            item["allocated_budget"] = new_budget
            item["updated_at"] = current_timestamp()
        self._audit(
            "adjust_budget",
            record_id,
            {"new_budget": new_budget},
        )
        return item
