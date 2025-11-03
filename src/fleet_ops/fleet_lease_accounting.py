"""Fleet lease accounting and management."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetLeaseAccountingManager(BaseManager):
    """Fleet lease accounting and financial reporting."""

    COLLECTION_NAME = "fleet_lease_accounting"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"vehicle_id", "lessor", "lease_term_months"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("vehicle_id", "")) > 100:
            raise ValidationError("vehicle_id too long (max 100)")
        if len(data.get("lessor", "")) > 200:
            raise ValidationError("lessor too long (max 200)")
        term = data.get("lease_term_months", 0)
        if not isinstance(term, (int, float)) or term <= 0:
            raise ValidationError("lease_term_months must be positive")

    def _allowed_fields(self) -> set:
        return {
            "buyout_price",
            "depreciation_rate",
            "early_termination_fee",
            "excess_mileage_rate",
            "interest_rate_pct",
            "lease_end_date",
            "lease_start_date",
            "lease_term_months",
            "lessor",
            "mileage_allowance",
            "monthly_payment",
            "notes",
            "residual_value",
            "right_of_use_asset",
            "tags",
            "total_lease_cost",
            "vehicle_id",
        }

    def lease_portfolio_overview(self) -> dict:
        """Overview of the fleet lease portfolio."""
        items = self.list_unbound()
        total_monthly = 0.0
        total_right_of_use = 0.0
        total_residual = 0.0
        active_leases = 0
        now = current_timestamp()[:10]
        by_lessor: dict[str, dict] = {}
        for item in items:
            monthly = float(item.get("monthly_payment", 0))
            rou = float(item.get("right_of_use_asset", 0))
            residual = float(item.get("residual_value", 0))
            end_date = item.get("lease_end_date", "")
            lessor = item.get("lessor", "unknown")
            is_active = end_date >= now if end_date else True
            if is_active:
                active_leases += 1
            total_monthly += monthly
            total_right_of_use += rou
            total_residual += residual
            if lessor not in by_lessor:
                by_lessor[lessor] = {
                    "count": 0,
                    "monthly": 0.0,
                }
            by_lessor[lessor]["count"] += 1
            by_lessor[lessor]["monthly"] += monthly
        lessor_summary: list[dict] = []
        for lessor, data in by_lessor.items():
            lessor_summary.append(
                {
                    "lessor": lessor,
                    "lease_count": data["count"],
                    "monthly_total": round(data["monthly"], 2),
                }
            )
        return {
            "total_leases": len(items),
            "active_leases": active_leases,
            "total_monthly_payment": round(total_monthly, 2),
            "total_right_of_use_asset": round(total_right_of_use, 2),
            "total_residual_value": round(total_residual, 2),
            "by_lessor": lessor_summary,
        }

    def cost_projection(self) -> dict:
        """Project future lease costs."""
        items = self.list_unbound()
        projections: list[dict] = []
        total_remaining = 0.0
        for item in items:
            monthly = float(item.get("monthly_payment", 0))
            term = int(item.get("lease_term_months", 0))
            end = item.get("lease_end_date", "")
            total_cost = monthly * term
            paid_so_far = float(item.get("total_lease_cost", 0))
            remaining = max(0, total_cost - paid_so_far)
            total_remaining += remaining
            projections.append(
                {
                    "vehicle_id": item.get("vehicle_id", ""),
                    "total_lease_cost": round(total_cost, 2),
                    "paid_to_date": round(paid_so_far, 2),
                    "remaining": round(remaining, 2),
                    "monthly_payment": monthly,
                    "lease_end": end,
                }
            )
        projections.sort(key=lambda x: x["remaining"], reverse=True)
        return {
            "total_remaining_cost": round(total_remaining, 2),
            "projections": projections[:10],
        }

    def buyout_analysis(self) -> dict:
        """Analyze lease buyout opportunities."""
        items = self.list_unbound()
        buyout_candidates: list[dict] = []
        for item in items:
            buyout = float(item.get("buyout_price", 0))
            residual = float(item.get("residual_value", 0))
            if buyout > 0 and residual > 0:
                savings = round(residual - buyout, 2)
                buyout_candidates.append(
                    {
                        "vehicle_id": item.get("vehicle_id", ""),
                        "buyout_price": round(buyout, 2),
                        "residual_value": round(residual, 2),
                        "potential_savings": savings,
                    }
                )
        buyout_candidates.sort(key=lambda x: x["potential_savings"], reverse=True)
        return {"buyout_candidates": buyout_candidates[:10]}

    def mileage_exposure(self) -> dict:
        """Analyze mileage exposure on leases."""
        items = self.list_unbound()
        exposure_data: list[dict] = []
        for item in items:
            allowance = int(item.get("mileage_allowance", 0))
            excess_rate = float(item.get("excess_mileage_rate", 0))
            if allowance > 0 and excess_rate > 0:
                exposure_data.append(
                    {
                        "vehicle_id": item.get("vehicle_id", ""),
                        "mileage_allowance": allowance,
                        "excess_rate_per_mile": excess_rate,
                        "max_exposure_per_1k": round(excess_rate * 1000, 2),
                    }
                )
        return {"mileage_exposures": exposure_data}

    def record_payment(self, lease_id: str, amount: float) -> dict:
        """Record a lease payment."""
        if amount <= 0:
            raise ValidationError("Payment amount must be positive")
        with self._guarded_write("record_payment", lease_id) as items:
            item = next((i for i in items if i["id"] == lease_id), None)
            if not item:
                raise NotFoundError(f"Lease {lease_id} not found")
            current_total = float(item.get("total_lease_cost", 0))
            item["total_lease_cost"] = round(current_total + amount, 2)
            item["updated_at"] = current_timestamp()
        self._audit(
            "record_payment",
            lease_id,
            {"amount": amount},
        )
        return item
