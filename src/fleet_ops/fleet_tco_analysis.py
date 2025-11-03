"""Fleet domain module: FleetTcoAnalysisManager."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetTcoAnalysisManager(BaseManager):
    """Manager for fleet total cost of ownership analysis."""

    COLLECTION_NAME = "fleet_tco_analysis"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"vehicle_id", "cost_category", "amount", "period"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("vehicle_id", "")) > 50:
            raise ValidationError("vehicle_id too long (max 50)")
        if len(data.get("cost_category", "")) > 100:
            raise ValidationError("cost_category too long (max 100)")
        amt = data.get("amount", 0)
        if not isinstance(amt, (int, float)) or amt < 0:
            raise ValidationError("amount cannot be negative")
        if len(data.get("period", "")) > 20:
            raise ValidationError("period too long (max 20)")
        if len(data.get("vendor", "")) > 200:
            raise ValidationError("vendor too long (max 200)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        return {
            "vehicle_id",
            "cost_category",
            "amount",
            "period",
            "vendor",
            "invoice_number",
            "tax_amount",
            "currency",
            "distance_at_cost_km",
            "is_recurring",
            "frequency_months",
            "notes",
            "tags",
        }

    def calculate_vehicle_tco(self, vehicle_id: str) -> dict:
        """Total cost of ownership for a single vehicle."""
        items = self.list_unbound()
        costs = [i for i in items if i.get("vehicle_id") == vehicle_id]
        if not costs:
            return {"vehicle_id": vehicle_id, "total_cost": 0.0, "categories": {}}
        category_totals: dict[str, float] = {}
        total = 0.0
        total_tax = 0.0
        max_distance = 0.0
        for c in costs:
            amt = c.get("amount", 0)
            cat = c.get("cost_category", "uncategorized")
            tax = c.get("tax_amount", 0)
            dist = c.get("distance_at_cost_km", 0)
            if isinstance(amt, (int, float)):
                category_totals[cat] = category_totals.get(cat, 0) + amt
                total += amt
            if isinstance(tax, (int, float)):
                total_tax += tax
            if isinstance(dist, (int, float)) and dist > max_distance:
                max_distance = dist
        cost_per_km = total / max_distance if max_distance > 0 else 0.0
        return {
            "vehicle_id": vehicle_id,
            "total_cost": round(total, 2),
            "total_tax": round(total_tax, 2),
            "cost_per_km": round(cost_per_km, 4),
            "max_distance_km": round(max_distance, 2),
            "categories": {k: round(v, 2) for k, v in category_totals.items()},
            "record_count": len(costs),
        }

    def compare_vehicles_tco(self) -> list[dict]:
        """Compare TCO across all vehicles, sorted highest to lowest."""
        items = self.list_unbound()
        vehicle_costs: dict[str, float] = {}
        for item in items:
            vid = item.get("vehicle_id", "")
            amt = item.get("amount", 0)
            if isinstance(amt, (int, float)):
                vehicle_costs[vid] = vehicle_costs.get(vid, 0) + amt
        result = [{"vehicle_id": vid, "total_cost": round(cost, 2)} for vid, cost in vehicle_costs.items()]
        result.sort(key=lambda x: x["total_cost"], reverse=True)  # type: ignore[arg-type,return-value]
        for idx, r in enumerate(result):
            r["rank"] = idx + 1
        return result

    def get_category_breakdown(self) -> dict[str, float]:
        """Fleet-wide cost breakdown by category."""
        items = self.list_unbound()
        categories: dict[str, float] = {}
        for item in items:
            cat = item.get("cost_category", "uncategorized")
            amt = item.get("amount", 0)
            if isinstance(amt, (int, float)):
                categories[cat] = categories.get(cat, 0) + amt
        return {k: round(v, 2) for k, v in categories.items()}

    def project_annual_cost(self, vehicle_id: str, months_of_data: int = 12) -> dict:
        """Project annual cost based on existing data."""
        if months_of_data <= 0:
            raise ValidationError("months_of_data must be positive")
        items = self.list_unbound()
        costs = [i for i in items if i.get("vehicle_id") == vehicle_id]
        total = sum(c.get("amount", 0) for c in costs if isinstance(c.get("amount"), (int, float)))
        monthly_avg = total / months_of_data
        projected_annual = monthly_avg * 12
        return {
            "vehicle_id": vehicle_id,
            "data_months": months_of_data,
            "total_recorded": round(total, 2),
            "monthly_average": round(monthly_avg, 2),
            "projected_annual": round(projected_annual, 2),
        }

    def record_cost(self, cost_id: str, verified_amount: float) -> dict:
        if verified_amount < 0:
            raise ValidationError("Verified amount cannot be negative")
        with self._guarded_write("record_cost", cost_id) as items:
            item = next((i for i in items if i["id"] == cost_id), None)
            if not item:
                raise NotFoundError(f"Cost record {cost_id} not found")
            item["amount"] = verified_amount
            item["verified"] = True
            item["updated_at"] = current_timestamp()
        self._audit("record_cost", cost_id, {"verified_amount": verified_amount})
        return item
