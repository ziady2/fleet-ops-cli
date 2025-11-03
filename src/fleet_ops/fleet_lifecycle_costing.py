"""Fleet domain module: FleetLifecycleCostingManager."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetLifecycleCostingManager(BaseManager):
    """Manager for fleet lifecycle costing and optimal replacement timing analysis."""

    COLLECTION_NAME = "fleet_lifecycle_costing"

    MAINTENANCE_ESCALATION_RATE = 0.08
    FUEL_EFFICIENCY_DECLINE_RATE = 0.02
    INSURANCE_ESCALATION_RATE = 0.05

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {
            "vehicle_id",
            "purchase_price",
            "annual_fuel_cost",
            "annual_maintenance_cost",
            "annual_insurance_cost",
        }
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("vehicle_id", "")) > 50:
            raise ValidationError("vehicle_id too long (max 50)")
        price = data.get("purchase_price", 0)
        if not isinstance(price, (int, float)) or price <= 0:
            raise ValidationError("purchase_price must be positive")
        for cost_field in ["annual_fuel_cost", "annual_maintenance_cost", "annual_insurance_cost"]:
            val = data.get(cost_field, 0)
            if not isinstance(val, (int, float)) or val < 0:
                raise ValidationError(f"{cost_field} cannot be negative")
        if len(data.get("vehicle_type", "")) > 30:
            raise ValidationError("vehicle_type too long (max 30)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        return {
            "vehicle_id",
            "purchase_price",
            "annual_fuel_cost",
            "annual_maintenance_cost",
            "annual_insurance_cost",
            "annual_registration_cost",
            "annual_depreciation_rate_pct",
            "salvage_value_min",
            "useful_life_years",
            "annual_km",
            "vehicle_type",
            "financing_interest_pct",
            "loan_term_years",
            "down_payment",
            "notes",
            "tags",
        }

    def _calculate_salvage(self, purchase_price: float, age: int, dep_rate: float, minimum: float) -> float:
        """Calculate salvage value using declining balance depreciation."""
        value = purchase_price
        for _ in range(age):
            value *= 1 - dep_rate / 100
        return max(value, minimum)

    def project_lifecycle_costs(self, record_id: str, years: int = 15) -> dict:
        """Project complete lifecycle costs year by year."""
        item = self.get(record_id)
        if not item:
            raise NotFoundError(f"Record {record_id} not found")
        if years < 1 or years > 30:
            raise ValidationError("years must be 1-30")
        purchase = item.get("purchase_price", 0)
        base_fuel = item.get("annual_fuel_cost", 0)
        base_maint = item.get("annual_maintenance_cost", 0)
        base_insurance = item.get("annual_insurance_cost", 0)
        registration = item.get("annual_registration_cost", 0)
        dep_rate = item.get("annual_depreciation_rate_pct", 15.0)
        salvage_min = item.get("salvage_value_min", 0)
        interest_rate = item.get("financing_interest_pct", 0)
        loan_term = item.get("loan_term_years", 0)
        down_payment = item.get("down_payment", 0)
        if not isinstance(purchase, (int, float)) or purchase <= 0:
            return {"record_id": record_id, "error": "Invalid purchase price"}
        if not isinstance(base_fuel, (int, float)):
            base_fuel = 0
        if not isinstance(base_maint, (int, float)):
            base_maint = 0
        if not isinstance(base_insurance, (int, float)):
            base_insurance = 0
        if not isinstance(registration, (int, float)):
            registration = 0
        if not isinstance(dep_rate, (int, float)):
            dep_rate = 15.0
        if not isinstance(salvage_min, (int, float)):
            salvage_min = 0
        if not isinstance(interest_rate, (int, float)):
            interest_rate = 0
        if not isinstance(loan_term, (int, float)):
            loan_term = 0
        if not isinstance(down_payment, (int, float)):
            down_payment = 0
        financed = purchase - down_payment
        annual_payment = 0.0
        if loan_term > 0 and interest_rate > 0 and financed > 0:
            r = interest_rate / 100
            annual_payment = financed * (r * (1 + r) ** loan_term) / ((1 + r) ** loan_term - 1)
        elif loan_term > 0 and financed > 0:
            annual_payment = financed / loan_term
        yearly_data = []
        cumulative_cost = down_payment
        total_fuel = 0.0
        total_maint = 0.0
        total_insurance = 0.0
        total_financing = 0.0
        total_registration = 0.0
        optimal_replacement_year = years
        lowest_annual_avg = float("inf")
        for yr in range(1, years + 1):
            fuel = base_fuel * (1 + self.FUEL_EFFICIENCY_DECLINE_RATE) ** (yr - 1)
            maint = base_maint * (1 + self.MAINTENANCE_ESCALATION_RATE) ** (yr - 1)
            ins = base_insurance * (1 + self.INSURANCE_ESCALATION_RATE) ** (yr - 1)
            financing = annual_payment if yr <= loan_term else 0
            year_total = fuel + maint + ins + registration + financing
            cumulative_cost += year_total
            total_fuel += fuel
            total_maint += maint
            total_insurance += ins
            total_financing += financing
            total_registration += registration
            salvage = self._calculate_salvage(purchase, yr, dep_rate, salvage_min)
            net_cost = cumulative_cost - salvage
            annual_avg = net_cost / yr
            if annual_avg < lowest_annual_avg:
                lowest_annual_avg = annual_avg
                optimal_replacement_year = yr
            yearly_data.append(
                {
                    "year": yr,
                    "fuel_cost": round(fuel, 2),
                    "maintenance_cost": round(maint, 2),
                    "insurance_cost": round(ins, 2),
                    "financing_cost": round(financing, 2),
                    "registration_cost": round(registration, 2),
                    "year_total_cost": round(year_total, 2),
                    "cumulative_cost": round(cumulative_cost, 2),
                    "salvage_value": round(salvage, 2),
                    "net_cost": round(net_cost, 2),
                    "avg_annual_cost": round(annual_avg, 2),
                }
            )
        total_lifecycle = cumulative_cost
        final_salvage = self._calculate_salvage(purchase, years, dep_rate, salvage_min)
        return {
            "record_id": record_id,
            "purchase_price": round(purchase, 2),
            "projection_years": years,
            "total_lifecycle_cost": round(total_lifecycle, 2),
            "total_fuel_cost": round(total_fuel, 2),
            "total_maintenance_cost": round(total_maint, 2),
            "total_insurance_cost": round(total_insurance, 2),
            "total_financing_cost": round(total_financing, 2),
            "total_registration_cost": round(total_registration, 2),
            "final_salvage_value": round(final_salvage, 2),
            "net_lifecycle_cost": round(total_lifecycle - final_salvage, 2),
            "optimal_replacement_year": optimal_replacement_year,
            "optimal_annual_avg_cost": round(lowest_annual_avg, 2),
            "yearly_breakdown": yearly_data,
        }

    def compare_vehicles(self) -> list[dict]:
        """Compare lifecycle cost efficiency across all vehicles."""
        items = self.list_unbound()
        comparisons = []
        for item in items:
            purchase = item.get("purchase_price", 0)
            fuel = item.get("annual_fuel_cost", 0)
            maint = item.get("annual_maintenance_cost", 0)
            ins = item.get("annual_insurance_cost", 0)
            if not isinstance(purchase, (int, float)) or purchase <= 0:
                continue
            if not isinstance(fuel, (int, float)):
                fuel = 0
            if not isinstance(maint, (int, float)):
                maint = 0
            if not isinstance(ins, (int, float)):
                ins = 0
            annual_operating = fuel + maint + ins
            five_year_cost = purchase + (annual_operating * 5)
            ten_year_cost = purchase + (annual_operating * 10)
            cost_per_year_5 = five_year_cost / 5
            cost_per_year_10 = ten_year_cost / 10
            comparisons.append(
                {
                    "vehicle_id": item.get("vehicle_id", ""),
                    "purchase_price": round(purchase, 2),
                    "annual_operating_cost": round(annual_operating, 2),
                    "five_year_total": round(five_year_cost, 2),
                    "ten_year_total": round(ten_year_cost, 2),
                    "avg_annual_cost_5yr": round(cost_per_year_5, 2),
                    "avg_annual_cost_10yr": round(cost_per_year_10, 2),
                }
            )
        comparisons.sort(key=lambda x: x["avg_annual_cost_10yr"])
        return comparisons

    def get_vehicles_past_optimal(self, current_year: int = 2025) -> list[dict]:
        """Vehicles that have exceeded their optimal replacement year."""
        items = self.list_unbound()
        result = []
        for item in items:
            useful_life = item.get("useful_life_years", 10)
            if not isinstance(useful_life, (int, float)):
                useful_life = 10
            result.append(item)
        return [i for i in result if isinstance(i.get("useful_life_years"), (int, float))]

    def update_annual_costs(self, record_id: str, fuel: float, maintenance: float, insurance: float) -> dict:
        if fuel < 0:
            raise ValidationError("Fuel cost cannot be negative")
        if maintenance < 0:
            raise ValidationError("Maintenance cost cannot be negative")
        if insurance < 0:
            raise ValidationError("Insurance cost cannot be negative")
        with self._guarded_write("update_annual_costs", record_id) as items:
            item = next((i for i in items if i["id"] == record_id), None)
            if not item:
                raise NotFoundError(f"Record {record_id} not found")
            item["annual_fuel_cost"] = fuel
            item["annual_maintenance_cost"] = maintenance
            item["annual_insurance_cost"] = insurance
            item["updated_at"] = current_timestamp()
        self._audit(
            "update_annual_costs",
            record_id,
            {
                "fuel": fuel,
                "maintenance": maintenance,
                "insurance": insurance,
            },
        )
        return item
