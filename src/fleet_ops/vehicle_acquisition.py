"""Vehicle acquisition and procurement management."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class VehicleAcquisitionManager(BaseManager):
    """Vehicle acquisition and procurement management."""

    COLLECTION_NAME = "vehicle_acquisitions"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"make", "model", "acquisition_type", "vehicle_type"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("make", "")) > 100:
            raise ValidationError("make too long (max 100)")
        if len(data.get("model", "")) > 100:
            raise ValidationError("model too long (max 100)")
        if len(data.get("vin", "")) > 17:
            raise ValidationError("vin too long (max 17)")
        if len(data.get("dealer_name", "")) > 200:
            raise ValidationError("dealer_name too long (max 200)")

    def _allowed_fields(self) -> set:
        return {
            "acquisition_type",
            "dealer_contact",
            "dealer_name",
            "delivery_date",
            "down_payment",
            "financing_type",
            "insurance_estimate",
            "interest_rate",
            "loan_amount",
            "loan_term_months",
            "make",
            "market_value",
            "model",
            "monthly_payment",
            "notes",
            "purchase_price",
            "registration_cost",
            "tags",
            "trade_in_value",
            "vehicle_type",
            "vin",
            "warranty_months",
            "year",
        }

    def total_cost_of_acquisition(self, acquisition_id: str) -> dict:
        """Compute total cost of acquisition."""

        item = self.get(acquisition_id)
        if not item:
            raise NotFoundError(f"Acquisition {acquisition_id} not found")
        purchase = float(item.get("purchase_price", 0))
        registration = float(item.get("registration_cost", 0))
        insurance = float(item.get("insurance_estimate", 0))
        trade_in = float(item.get("trade_in_value", 0))
        loan_amount = float(item.get("loan_amount", 0))
        interest_rate = float(item.get("interest_rate", 0))
        loan_term = int(item.get("loan_term_months", 0))
        total_interest = 0.0
        if loan_amount > 0 and interest_rate > 0 and loan_term > 0:
            monthly_rate = interest_rate / 100 / 12
            total_payments = (
                loan_amount
                * (monthly_rate * (1 + monthly_rate) ** loan_term)
                / ((1 + monthly_rate) ** loan_term - 1)
                * loan_term
            )
            total_interest = round(total_payments - loan_amount, 2)
        net_cost = purchase - trade_in + registration + insurance + total_interest
        return {
            "acquisition_id": acquisition_id,
            "purchase_price": purchase,
            "trade_in_value": trade_in,
            "registration": registration,
            "insurance_first_year": insurance,
            "total_interest": total_interest,
            "net_acquisition_cost": round(net_cost, 2),
            "cost_per_month": round(net_cost / max(loan_term, 12), 2),
        }

    def fleet_expansion_forecast(self, budget: float, avg_cost: float) -> dict:
        """Compute fleet expansion forecast."""

        if budget <= 0:
            raise ValidationError("Budget must be positive")
        if avg_cost <= 0:
            raise ValidationError("Average cost must be positive")
        items = self.list_unbound()
        current_fleet_size = len(items)
        max_new_vehicles = int(budget / avg_cost)
        total_after = current_fleet_size + max_new_vehicles
        by_type: dict[str, int] = {}
        for item in items:
            vtype = item.get("vehicle_type", "unknown")
            by_type[vtype] = by_type.get(vtype, 0) + 1
        expansion_rate = round(max_new_vehicles / current_fleet_size * 100, 1) if current_fleet_size > 0 else 0.0
        remaining_budget = round(budget - (max_new_vehicles * avg_cost), 2)
        return {
            "current_fleet_size": current_fleet_size,
            "budget": budget,
            "avg_cost_per_vehicle": avg_cost,
            "max_new_vehicles": max_new_vehicles,
            "projected_fleet_size": total_after,
            "expansion_rate_pct": expansion_rate,
            "remaining_budget": remaining_budget,
            "current_type_distribution": by_type,
        }

    def financing_summary(self) -> dict:
        """Compute financing summary."""

        items = self.list_unbound()
        total_loan = 0.0
        total_monthly = 0.0
        financed_count = 0
        cash_count = 0
        leased_count = 0
        weighted_rate_sum = 0.0
        for item in items:
            ftype = item.get("financing_type", "cash")
            loan = float(item.get("loan_amount", 0))
            monthly = float(item.get("monthly_payment", 0))
            rate = float(item.get("interest_rate", 0))
            if ftype == "finance" or loan > 0:
                financed_count += 1
                total_loan += loan
                total_monthly += monthly
                weighted_rate_sum += rate * loan
            elif ftype == "lease":
                leased_count += 1
                total_monthly += monthly
            else:
                cash_count += 1
        avg_rate = round(weighted_rate_sum / total_loan, 2) if total_loan > 0 else 0.0
        return {
            "total_vehicles": len(items),
            "financed": financed_count,
            "leased": leased_count,
            "cash_purchases": cash_count,
            "total_outstanding_loans": round(total_loan, 2),
            "total_monthly_payments": round(total_monthly, 2),
            "annual_payment_obligation": round(total_monthly * 12, 2),
            "weighted_avg_interest_rate": avg_rate,
        }

    def dealer_performance_report(self) -> dict:
        """Compute dealer performance report."""

        items = self.list_unbound()
        dealers: dict[str, dict] = {}
        for item in items:
            dealer = item.get("dealer_name", "unknown")
            if dealer not in dealers:
                dealers[dealer] = {"count": 0, "total_spend": 0.0, "avg_warranty": 0.0, "warranty_sum": 0}
            dealers[dealer]["count"] += 1
            dealers[dealer]["total_spend"] += float(item.get("purchase_price", 0))
            dealers[dealer]["warranty_sum"] += int(item.get("warranty_months", 0))
        result: list[dict] = []
        for dealer, data in dealers.items():
            count = data["count"]
            result.append(
                {
                    "dealer": dealer,
                    "vehicles_purchased": count,
                    "total_spend": round(data["total_spend"], 2),
                    "avg_price": round(data["total_spend"] / count, 2),
                    "avg_warranty_months": round(data["warranty_sum"] / count, 1),
                }
            )
        result.sort(key=lambda x: x["total_spend"], reverse=True)
        return {
            "total_dealers": len(dealers),
            "dealer_rankings": result,
            "top_dealer": result[0]["dealer"] if result else "",
        }

    def approve_acquisition(self, acquisition_id: str, approved_by: str) -> dict:
        """Compute approve acquisition."""

        if not approved_by or len(approved_by) > 200:
            raise ValidationError("Approver name is required and must be under 200 chars")
        with self._guarded_write("approve_acquisition", acquisition_id) as items:
            item = next((i for i in items if i["id"] == acquisition_id), None)
            if not item:
                raise NotFoundError(f"Acquisition {acquisition_id} not found")
            item["approved_by"] = approved_by
            item["approval_date"] = current_timestamp()
            item["updated_at"] = current_timestamp()
        self._audit("approve_acquisition", acquisition_id, {"approved_by": approved_by})
        return item
