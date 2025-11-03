"""Fleet budget planning and tracking."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetBudgetingManager(BaseManager):
    """Fleet budget planning and tracking."""

    COLLECTION_NAME = "fleet_budgets"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"department", "fiscal_year", "budget_name"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("budget_name", "")) > 200:
            raise ValidationError("budget_name too long (max 200)")
        if len(data.get("fiscal_year", "")) > 10:
            raise ValidationError("fiscal_year too long (max 10)")
        if len(data.get("department", "")) > 100:
            raise ValidationError("department too long (max 100)")

    def _allowed_fields(self) -> set:
        return {
            "allocated_capital",
            "allocated_fuel",
            "allocated_insurance",
            "allocated_labor",
            "allocated_maintenance",
            "allocated_other",
            "allocated_tolls",
            "approval_required_above",
            "budget_name",
            "department",
            "fiscal_year",
            "notes",
            "spent_capital",
            "spent_fuel",
            "spent_insurance",
            "spent_labor",
            "spent_maintenance",
            "spent_other",
            "spent_tolls",
            "tags",
            "total_budget",
            "variance_threshold_pct",
        }

    def budget_vs_actual(self, budget_id: str) -> dict:
        """Compute budget vs actual."""

        item = self.get(budget_id)
        if not item:
            raise NotFoundError(f"Budget {budget_id} not found")
        categories = ["fuel", "maintenance", "insurance", "labor", "capital", "tolls", "other"]
        analysis: dict[str, dict] = {}
        total_allocated = 0.0
        total_spent = 0.0
        for cat in categories:
            allocated = float(item.get(f"allocated_{cat}", 0))
            spent = float(item.get(f"spent_{cat}", 0))
            variance = allocated - spent
            variance_pct = round((variance / allocated) * 100, 1) if allocated > 0 else 0.0
            total_allocated += allocated
            total_spent += spent
            analysis[cat] = {
                "allocated": allocated,
                "spent": spent,
                "variance": round(variance, 2),
                "variance_pct": variance_pct,
                "over_budget": spent > allocated,
            }
        overall_variance = round(total_allocated - total_spent, 2)
        return {
            "budget_id": budget_id,
            "budget_name": item.get("budget_name", ""),
            "total_allocated": round(total_allocated, 2),
            "total_spent": round(total_spent, 2),
            "overall_variance": overall_variance,
            "overall_variance_pct": round(overall_variance / total_allocated * 100, 1) if total_allocated > 0 else 0.0,
            "categories": analysis,
            "over_budget": total_spent > total_allocated,
        }

    def spending_forecast(self, budget_id: str, months_elapsed: int, total_months: int) -> dict:
        """Compute spending forecast."""

        if months_elapsed <= 0 or total_months <= 0:
            raise ValidationError("Months must be positive")
        if months_elapsed > total_months:
            raise ValidationError("Elapsed months cannot exceed total months")
        item = self.get(budget_id)
        if not item:
            raise NotFoundError(f"Budget {budget_id} not found")
        categories = ["fuel", "maintenance", "insurance", "labor", "capital", "tolls", "other"]
        forecasts: dict[str, dict] = {}
        total_projected = 0.0
        total_allocated = 0.0
        for cat in categories:
            allocated = float(item.get(f"allocated_{cat}", 0))
            spent = float(item.get(f"spent_{cat}", 0))
            monthly_rate = spent / months_elapsed if months_elapsed > 0 else 0
            projected = round(monthly_rate * total_months, 2)
            remaining_budget = allocated - spent
            months_remaining = total_months - months_elapsed
            monthly_budget_remaining = round(remaining_budget / months_remaining, 2) if months_remaining > 0 else 0.0
            total_projected += projected
            total_allocated += allocated
            forecasts[cat] = {
                "allocated": allocated,
                "spent_so_far": spent,
                "monthly_burn_rate": round(monthly_rate, 2),
                "projected_annual": projected,
                "projected_variance": round(allocated - projected, 2),
                "monthly_budget_remaining": monthly_budget_remaining,
                "on_track": projected <= allocated,
            }
        return {
            "budget_id": budget_id,
            "months_elapsed": months_elapsed,
            "total_months": total_months,
            "total_projected_spend": round(total_projected, 2),
            "total_allocated": round(total_allocated, 2),
            "projected_surplus_deficit": round(total_allocated - total_projected, 2),
            "categories": forecasts,
        }

    def department_comparison(self) -> dict:
        """Compute department comparison."""

        items = self.list_unbound()
        departments: dict[str, dict] = {}
        for item in items:
            dept = item.get("department", "unknown")
            if dept not in departments:
                departments[dept] = {"budgets": 0, "total_allocated": 0.0, "total_spent": 0.0}
            departments[dept]["budgets"] += 1
            categories = ["fuel", "maintenance", "insurance", "labor", "capital", "tolls", "other"]
            for cat in categories:
                departments[dept]["total_allocated"] += float(item.get(f"allocated_{cat}", 0))
                departments[dept]["total_spent"] += float(item.get(f"spent_{cat}", 0))
        rankings: list[dict] = []
        for dept, data in departments.items():
            alloc = data["total_allocated"]
            spent = data["total_spent"]
            utilization = round(spent / alloc * 100, 1) if alloc > 0 else 0.0
            rankings.append(
                {
                    "department": dept,
                    "budgets": data["budgets"],
                    "total_allocated": round(alloc, 2),
                    "total_spent": round(spent, 2),
                    "utilization_pct": utilization,
                    "variance": round(alloc - spent, 2),
                }
            )
        rankings.sort(key=lambda x: x["utilization_pct"])
        return {
            "departments": rankings,
            "most_efficient": rankings[0]["department"] if rankings else "",
            "least_efficient": rankings[-1]["department"] if rankings else "",
        }

    def variance_alerts(self) -> list[dict]:
        """Compute variance alerts."""

        items = self.list_unbound()
        alerts: list[dict] = []
        categories = ["fuel", "maintenance", "insurance", "labor", "capital", "tolls", "other"]
        for item in items:
            threshold = float(item.get("variance_threshold_pct", 10))
            for cat in categories:
                allocated = float(item.get(f"allocated_{cat}", 0))
                spent = float(item.get(f"spent_{cat}", 0))
                if allocated > 0:
                    variance_pct = round((spent - allocated) / allocated * 100, 1)
                    if variance_pct > threshold:
                        alerts.append(
                            {
                                "budget_id": item["id"],
                                "budget_name": item.get("budget_name", ""),
                                "department": item.get("department", ""),
                                "category": cat,
                                "allocated": allocated,
                                "spent": spent,
                                "variance_pct": variance_pct,
                                "threshold_pct": threshold,
                                "overage": round(spent - allocated, 2),
                                "severity": "critical" if variance_pct > threshold * 2 else "warning",
                            }
                        )
        alerts.sort(key=lambda x: x["variance_pct"], reverse=True)
        return alerts

    def allocate_budget(self, budget_id: str, category: str, amount: float) -> dict:
        """Compute allocate budget."""

        valid_categories = {"fuel", "maintenance", "insurance", "labor", "capital", "tolls", "other"}
        if category not in valid_categories:
            raise ValidationError(f"Invalid category. Must be one of: {valid_categories}")
        if amount < 0:
            raise ValidationError("Amount cannot be negative")
        with self._guarded_write("allocate_budget", budget_id) as items:
            item = next((i for i in items if i["id"] == budget_id), None)
            if not item:
                raise NotFoundError(f"Budget {budget_id} not found")
            field = f"allocated_{category}"
            old_amount = float(item.get(field, 0))
            item[field] = amount
            item["updated_at"] = current_timestamp()
        self._audit(
            "allocate_budget",
            budget_id,
            {
                "category": category,
                "old_amount": old_amount,
                "new_amount": amount,
            },
        )
        return item
