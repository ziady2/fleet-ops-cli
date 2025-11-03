"""Fleet domain module: FleetOperatingRatioManager."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetOperatingRatioManager(BaseManager):
    """Manager for fleet operating ratio and financial health analysis."""

    COLLECTION_NAME = "fleet_operating_ratio"

    COST_CATEGORIES = [
        "fuel_cost",
        "labor_cost",
        "maintenance_cost",
        "insurance_cost",
        "depreciation_cost",
        "toll_cost",
        "admin_cost",
        "lease_cost",
    ]

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"period", "revenue", "vehicle_count"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("period", "")) > 20:
            raise ValidationError("period too long (max 20)")
        rev = data.get("revenue", 0)
        if not isinstance(rev, (int, float)) or rev < 0:
            raise ValidationError("revenue cannot be negative")
        vc = data.get("vehicle_count", 0)
        if not isinstance(vc, (int, float)) or vc <= 0:
            raise ValidationError("vehicle_count must be positive")
        if len(data.get("region", "")) > 100:
            raise ValidationError("region too long (max 100)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        return {
            "period",
            "revenue",
            "vehicle_count",
            "fuel_cost",
            "labor_cost",
            "maintenance_cost",
            "insurance_cost",
            "depreciation_cost",
            "toll_cost",
            "admin_cost",
            "lease_cost",
            "region",
            "notes",
            "tags",
        }

    def calculate_operating_ratio(self, record_id: str) -> dict:
        """Calculate operating ratio and cost breakdown analysis."""
        item = self.get(record_id)
        if not item:
            raise NotFoundError(f"Record {record_id} not found")
        revenue = item.get("revenue", 0)
        if not isinstance(revenue, (int, float)) or revenue <= 0:
            return {"record_id": record_id, "error": "No revenue data"}
        vehicles = item.get("vehicle_count", 1)
        if not isinstance(vehicles, (int, float)) or vehicles <= 0:
            vehicles = 1
        total_cost = 0.0
        cost_breakdown = {}
        for cat in self.COST_CATEGORIES:
            val = item.get(cat, 0)
            if not isinstance(val, (int, float)):
                val = 0
            cost_breakdown[cat] = round(val, 2)
            total_cost += val
        operating_ratio = (total_cost / revenue) * 100
        profit = revenue - total_cost
        margin_pct = (profit / revenue) * 100
        rev_per_vehicle = revenue / vehicles
        cost_per_vehicle = total_cost / vehicles
        profit_per_vehicle = profit / vehicles
        cost_pct_of_revenue = {}
        for cat, val in cost_breakdown.items():
            cost_pct_of_revenue[cat] = round((val / revenue) * 100, 2) if revenue > 0 else 0.0
        largest_cost = max(cost_breakdown, key=lambda k: cost_breakdown[k]) if cost_breakdown else "none"
        return {
            "record_id": record_id,
            "revenue": round(revenue, 2),
            "total_cost": round(total_cost, 2),
            "operating_ratio_pct": round(operating_ratio, 2),
            "profit": round(profit, 2),
            "margin_pct": round(margin_pct, 2),
            "revenue_per_vehicle": round(rev_per_vehicle, 2),
            "cost_per_vehicle": round(cost_per_vehicle, 2),
            "profit_per_vehicle": round(profit_per_vehicle, 2),
            "cost_breakdown": cost_breakdown,
            "cost_pct_of_revenue": cost_pct_of_revenue,
            "largest_cost_category": largest_cost,
        }

    def get_fleet_financial_summary(self) -> dict:
        """Fleet-wide financial health summary across all periods."""
        items = self.list_unbound()
        if not items:
            return {"periods": 0, "avg_operating_ratio": 0.0}
        total_rev = 0.0
        total_cost = 0.0
        ratios = []
        for item in items:
            rev = item.get("revenue", 0)
            if not isinstance(rev, (int, float)) or rev <= 0:
                continue
            period_cost = 0.0
            for cat in self.COST_CATEGORIES:
                val = item.get(cat, 0)
                if isinstance(val, (int, float)):
                    period_cost += val
            total_rev += rev
            total_cost += period_cost
            ratios.append((period_cost / rev) * 100)
        avg_ratio = sum(ratios) / len(ratios) if ratios else 0.0
        best = min(ratios) if ratios else 0.0
        worst = max(ratios) if ratios else 0.0
        overall_profit = total_rev - total_cost
        overall_margin = (overall_profit / total_rev * 100) if total_rev > 0 else 0.0
        return {
            "periods": len(ratios),
            "total_revenue": round(total_rev, 2),
            "total_cost": round(total_cost, 2),
            "overall_profit": round(overall_profit, 2),
            "overall_margin_pct": round(overall_margin, 2),
            "avg_operating_ratio": round(avg_ratio, 2),
            "best_operating_ratio": round(best, 2),
            "worst_operating_ratio": round(worst, 2),
        }

    def get_unprofitable_periods(self) -> list[dict]:
        """Periods where operating ratio exceeds 100% (loss-making)."""
        items = self.list_unbound()
        result = []
        for item in items:
            rev = item.get("revenue", 0)
            if not isinstance(rev, (int, float)) or rev <= 0:
                continue
            period_cost = 0.0
            for cat in self.COST_CATEGORIES:
                val = item.get(cat, 0)
                if isinstance(val, (int, float)):
                    period_cost += val
            ratio = (period_cost / rev) * 100
            if ratio > 100:
                result.append(item)
        return result

    def update_costs(self, record_id: str, cost_updates: dict) -> dict:
        """Update cost category values for a period."""
        valid_cats = set(self.COST_CATEGORIES)
        invalid = set(cost_updates.keys()) - valid_cats
        if invalid:
            raise ValidationError(f"Invalid cost categories: {invalid}")
        for val in cost_updates.values():
            if not isinstance(val, (int, float)) or val < 0:
                raise ValidationError("Cost values must be non-negative numbers")
        with self._guarded_write("update_costs", record_id) as items:
            item = next((i for i in items if i["id"] == record_id), None)
            if not item:
                raise NotFoundError(f"Record {record_id} not found")
            item.update(cost_updates)
            item["updated_at"] = current_timestamp()
        self._audit("update_costs", record_id, {"updated_categories": list(cost_updates.keys())})
        return item
