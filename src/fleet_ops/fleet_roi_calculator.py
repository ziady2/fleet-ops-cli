"""Fleet domain module: FleetRoiCalculatorManager."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetRoiCalculatorManager(BaseManager):
    """Manager for fleet return-on-investment analysis and payback period calculation."""

    COLLECTION_NAME = "fleet_roi_calculator"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"vehicle_id", "purchase_price", "annual_revenue", "annual_operating_cost"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("vehicle_id", "")) > 50:
            raise ValidationError("vehicle_id too long (max 50)")
        price = data.get("purchase_price", 0)
        if not isinstance(price, (int, float)) or price <= 0:
            raise ValidationError("purchase_price must be positive")
        rev = data.get("annual_revenue", 0)
        if not isinstance(rev, (int, float)) or rev < 0:
            raise ValidationError("annual_revenue cannot be negative")
        cost = data.get("annual_operating_cost", 0)
        if not isinstance(cost, (int, float)) or cost < 0:
            raise ValidationError("annual_operating_cost cannot be negative")
        if len(data.get("vehicle_type", "")) > 30:
            raise ValidationError("vehicle_type too long (max 30)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        return {
            "vehicle_id",
            "purchase_price",
            "annual_revenue",
            "annual_operating_cost",
            "useful_life_years",
            "salvage_value",
            "financing_cost",
            "insurance_annual",
            "maintenance_annual",
            "fuel_annual",
            "vehicle_type",
            "discount_rate_pct",
            "acquisition_date",
            "notes",
            "tags",
        }

    def calculate_roi(self, record_id: str) -> dict:
        """Calculate comprehensive ROI metrics for a vehicle investment."""
        item = self.get(record_id)
        if not item:
            raise NotFoundError(f"Record {record_id} not found")
        purchase = item.get("purchase_price", 0)
        annual_rev = item.get("annual_revenue", 0)
        annual_op_cost = item.get("annual_operating_cost", 0)
        useful_life = item.get("useful_life_years", 10)
        salvage = item.get("salvage_value", 0)
        financing = item.get("financing_cost", 0)
        insurance = item.get("insurance_annual", 0)
        maintenance = item.get("maintenance_annual", 0)
        fuel = item.get("fuel_annual", 0)
        discount_rate = item.get("discount_rate_pct", 8.0)
        for name in [
            "purchase",
            "annual_rev",
            "annual_op_cost",
            "useful_life",
            "salvage",
            "financing",
            "insurance",
            "maintenance",
            "fuel",
            "discount_rate",
        ]:
            val = locals()[name]
            if not isinstance(val, (int, float)):
                locals()[name] = 0
        if not isinstance(purchase, (int, float)) or purchase <= 0:
            return {"record_id": record_id, "error": "Invalid purchase price"}
        if not isinstance(annual_rev, (int, float)):
            annual_rev = 0
        if not isinstance(annual_op_cost, (int, float)):
            annual_op_cost = 0
        if not isinstance(useful_life, (int, float)) or useful_life <= 0:
            useful_life = 10
        if not isinstance(salvage, (int, float)):
            salvage = 0
        if not isinstance(financing, (int, float)):
            financing = 0
        if not isinstance(insurance, (int, float)):
            insurance = 0
        if not isinstance(maintenance, (int, float)):
            maintenance = 0
        if not isinstance(fuel, (int, float)):
            fuel = 0
        if not isinstance(discount_rate, (int, float)):
            discount_rate = 8.0
        total_annual_cost = annual_op_cost + insurance + maintenance + fuel + financing
        annual_net_income = annual_rev - total_annual_cost
        total_investment = purchase - salvage
        simple_roi_pct = (annual_net_income / purchase * 100) if purchase > 0 else 0.0
        payback_years = purchase / annual_net_income if annual_net_income > 0 else float("inf")
        lifetime_profit = (annual_net_income * useful_life) - purchase + salvage
        lifetime_roi_pct = (lifetime_profit / purchase * 100) if purchase > 0 else 0.0
        r = discount_rate / 100
        npv = -purchase
        for year in range(1, int(useful_life) + 1):
            npv += annual_net_income / ((1 + r) ** year)
        npv += salvage / ((1 + r) ** useful_life)
        annual_depreciation = (purchase - salvage) / useful_life if useful_life > 0 else 0
        cost_per_revenue_dollar = total_annual_cost / annual_rev if annual_rev > 0 else 0.0
        irr_estimate = 0.0
        if purchase > 0 and annual_net_income > 0:
            irr_estimate = (annual_net_income / purchase) * 100
        monthly_net = annual_net_income / 12
        break_even_months = int(payback_years * 12) if payback_years != float("inf") else -1
        return {
            "record_id": record_id,
            "purchase_price": round(purchase, 2),
            "annual_revenue": round(annual_rev, 2),
            "total_annual_cost": round(total_annual_cost, 2),
            "annual_net_income": round(annual_net_income, 2),
            "simple_roi_pct": round(simple_roi_pct, 2),
            "payback_years": round(payback_years, 2) if payback_years != float("inf") else -1,
            "lifetime_profit": round(lifetime_profit, 2),
            "lifetime_roi_pct": round(lifetime_roi_pct, 2),
            "npv": round(npv, 2),
            "irr_estimate_pct": round(irr_estimate, 2),
            "annual_depreciation": round(annual_depreciation, 2),
            "cost_per_revenue_dollar": round(cost_per_revenue_dollar, 4),
            "monthly_net_income": round(monthly_net, 2),
            "break_even_months": break_even_months,
        }

    def get_fleet_roi_summary(self) -> dict:
        """Fleet-wide ROI summary across all vehicles."""
        items = self.list_unbound()
        total_investment = 0.0
        total_annual_rev = 0.0
        total_annual_cost = 0.0
        rois = []
        for item in items:
            purchase = item.get("purchase_price", 0)
            rev = item.get("annual_revenue", 0)
            cost = item.get("annual_operating_cost", 0)
            if not isinstance(purchase, (int, float)) or purchase <= 0:
                continue
            if not isinstance(rev, (int, float)):
                rev = 0
            if not isinstance(cost, (int, float)):
                cost = 0
            total_investment += purchase
            total_annual_rev += rev
            total_annual_cost += cost
            net = rev - cost
            roi = (net / purchase * 100) if purchase > 0 else 0.0
            rois.append(roi)
        avg_roi = sum(rois) / len(rois) if rois else 0.0
        fleet_net = total_annual_rev - total_annual_cost
        fleet_roi = (fleet_net / total_investment * 100) if total_investment > 0 else 0.0
        return {
            "vehicle_count": len(rois),
            "total_investment": round(total_investment, 2),
            "total_annual_revenue": round(total_annual_rev, 2),
            "total_annual_cost": round(total_annual_cost, 2),
            "fleet_net_income": round(fleet_net, 2),
            "fleet_roi_pct": round(fleet_roi, 2),
            "avg_vehicle_roi_pct": round(avg_roi, 2),
            "best_roi_pct": round(max(rois), 2) if rois else 0.0,
            "worst_roi_pct": round(min(rois), 2) if rois else 0.0,
        }

    def get_underperforming_vehicles(self, min_roi_pct: float = 5.0) -> list[dict]:
        """Vehicles with ROI below the threshold."""
        items = self.list_unbound()
        result = []
        for item in items:
            purchase = item.get("purchase_price", 0)
            rev = item.get("annual_revenue", 0)
            cost = item.get("annual_operating_cost", 0)
            if not isinstance(purchase, (int, float)) or purchase <= 0:
                continue
            if not isinstance(rev, (int, float)):
                rev = 0
            if not isinstance(cost, (int, float)):
                cost = 0
            roi = (rev - cost) / purchase * 100
            if roi < min_roi_pct:
                result.append(item)
        return result

    def update_financials(self, record_id: str, annual_revenue: float, annual_operating_cost: float) -> dict:
        if annual_revenue < 0:
            raise ValidationError("Annual revenue cannot be negative")
        if annual_operating_cost < 0:
            raise ValidationError("Annual operating cost cannot be negative")
        with self._guarded_write("update_financials", record_id) as items:
            item = next((i for i in items if i["id"] == record_id), None)
            if not item:
                raise NotFoundError(f"Record {record_id} not found")
            item["annual_revenue"] = annual_revenue
            item["annual_operating_cost"] = annual_operating_cost
            item["updated_at"] = current_timestamp()
        self._audit(
            "update_financials",
            record_id,
            {
                "annual_revenue": annual_revenue,
                "annual_operating_cost": annual_operating_cost,
            },
        )
        return item
