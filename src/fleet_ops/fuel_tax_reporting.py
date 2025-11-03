"""Domain manager for fuel tax reports."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp, generate_id
from .validators import sanitize_text


class FuelTaxReportingManager(BaseManager):
    """Manager for fuel tax reports operations."""

    COLLECTION_NAME = "fuel_tax_reports"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"quarter", "year", "jurisdiction"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(str(data.get("jurisdiction", ""))) > 100:
            raise ValidationError("jurisdiction too long (max 100)")
        if len(str(data.get("notes", ""))) > 500:
            raise ValidationError("notes too long (max 500)")
        if len(str(data.get("filing_status", ""))) > 30:
            raise ValidationError("filing_status too long (max 30)")

    def _allowed_fields(self) -> set[str]:
        return {
            "quarter",
            "tax_rate",
            "taxable_miles",
            "filing_status",
            "notes",
            "total_miles",
            "year",
            "tax_paid_gallons",
            "jurisdiction",
        }

    def record_fuel_purchase(self, report_id: str, gallons: float, price_per_gallon: float, state: str) -> dict:
        """Record a fuel purchase for IFTA reporting."""
        if gallons <= 0:
            raise ValidationError("Gallons must be positive")
        if price_per_gallon <= 0:
            raise ValidationError("Price per gallon must be positive")
        if len(state) > 50:
            raise ValidationError("state too long (max 50)")
        with self._guarded_write("record_fuel", report_id) as items:
            report = next((r for r in items if r["id"] == report_id), None)
            if not report:
                raise NotFoundError(f"Report {report_id} not found")
            purchases = report.get("fuel_purchases", [])
            purchases.append(
                {
                    "id": generate_id(),
                    "gallons": round(gallons, 3),
                    "price_per_gallon": round(price_per_gallon, 4),
                    "total_cost": round(gallons * price_per_gallon, 2),
                    "state": state,
                    "date": current_timestamp(),
                }
            )
            report["fuel_purchases"] = purchases
            report["total_gallons"] = round(sum(p["gallons"] for p in purchases), 3)
            report["total_fuel_cost"] = round(sum(p["total_cost"] for p in purchases), 2)
            report["updated_at"] = current_timestamp()
        self._audit("record_fuel", report_id, {"gallons": gallons, "state": state})
        return report

    def record_mileage(self, report_id: str, state: str, miles: float) -> dict:
        """Record miles driven in a specific state for IFTA."""
        if miles < 0:
            raise ValidationError("Miles cannot be negative")
        if len(state) > 50:
            raise ValidationError("state too long (max 50)")
        with self._guarded_write("record_mileage", report_id) as items:
            report = next((r for r in items if r["id"] == report_id), None)
            if not report:
                raise NotFoundError(f"Report {report_id} not found")
            state_miles = report.get("state_miles", {})
            state_miles[state] = state_miles.get(state, 0) + miles
            report["state_miles"] = state_miles
            report["total_miles"] = round(sum(state_miles.values()), 1)
            report["updated_at"] = current_timestamp()
        self._audit("record_mileage", report_id, {"state": state, "miles": miles})
        return report

    def calculate_ifta_tax(self, report_id: str) -> dict:
        """Calculate IFTA tax owed/credit per jurisdiction based on miles and fuel."""
        reports = self.list_unbound()
        report = next((r for r in reports if r["id"] == report_id), None)
        if not report:
            raise NotFoundError(f"Report {report_id} not found")
        total_miles = report.get("total_miles", 0)
        total_gallons = report.get("total_gallons", 0)
        if total_miles == 0:
            return {"report_id": report_id, "mpg": 0, "tax_by_state": {}, "net_tax": 0}
        fleet_mpg = total_miles / max(total_gallons, 1)
        state_miles = report.get("state_miles", {})
        purchases = report.get("fuel_purchases", [])
        gallons_by_state: dict[str, float] = {}
        for p in purchases:
            st = p.get("state", "")
            gallons_by_state[st] = gallons_by_state.get(st, 0) + p.get("gallons", 0)
        tax_rate = report.get("tax_rate", 0.50)
        tax_by_state = {}
        net_tax = 0.0
        for state, miles in state_miles.items():
            taxable_gallons = miles / fleet_mpg
            purchased_gallons = gallons_by_state.get(state, 0)
            difference = taxable_gallons - purchased_gallons
            tax_due = difference * tax_rate
            tax_by_state[state] = {
                "miles": round(miles, 1),
                "taxable_gallons": round(taxable_gallons, 3),
                "purchased_gallons": round(purchased_gallons, 3),
                "net_gallons": round(difference, 3),
                "tax_due": round(tax_due, 2),
            }
            net_tax += tax_due
        return {
            "report_id": report_id,
            "fleet_mpg": round(fleet_mpg, 2),
            "total_miles": round(total_miles, 1),
            "total_gallons": round(total_gallons, 3),
            "tax_by_state": tax_by_state,
            "net_tax": round(net_tax, 2),
        }

    def submit_filing(self, report_id: str, confirmation: str) -> dict:
        """Submit the IFTA filing."""
        if len(confirmation) > 100:
            raise ValidationError("confirmation too long (max 100)")
        with self._guarded_write("submit_filing", report_id) as items:
            report = next((r for r in items if r["id"] == report_id), None)
            if not report:
                raise NotFoundError(f"Report {report_id} not found")
            if report.get("filing_status") == "submitted":
                raise ValidationError("Filing already submitted")
            report["filing_status"] = "submitted"
            report["confirmation_number"] = confirmation
            report["submitted_at"] = current_timestamp()
            report["updated_at"] = current_timestamp()
        self._audit("submit_filing", report_id, {"confirmation": confirmation})
        return report

    def get_quarterly_summary(self, year: int, quarter: int) -> dict:
        """Summarize all IFTA data for a quarter."""
        if quarter < 1 or quarter > 4:
            raise ValidationError("Quarter must be 1-4")
        reports = self.list_unbound()
        q_reports = [r for r in reports if r.get("year") == year and r.get("quarter") == quarter]
        total_miles = sum(r.get("total_miles", 0) for r in q_reports)
        total_gallons = sum(r.get("total_gallons", 0) for r in q_reports)
        total_cost = sum(r.get("total_fuel_cost", 0) for r in q_reports)
        submitted = [r for r in q_reports if r.get("filing_status") == "submitted"]
        return {
            "year": year,
            "quarter": quarter,
            "report_count": len(q_reports),
            "submitted_count": len(submitted),
            "total_miles": round(total_miles, 1),
            "total_gallons": round(total_gallons, 3),
            "total_fuel_cost": round(total_cost, 2),
            "avg_mpg": round(total_miles / max(total_gallons, 1), 2),
            "avg_cost_per_mile": round(total_cost / max(total_miles, 1), 4),
        }
