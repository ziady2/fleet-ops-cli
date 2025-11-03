"""Fleet domain module: FleetInsuranceCalculatorManager."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetInsuranceCalculatorManager(BaseManager):
    """Manager for fleet insurance premium calculation and risk assessment."""

    COLLECTION_NAME = "fleet_insurance_calculator"

    BASE_RATES = {
        "truck": 2400.0,
        "van": 1800.0,
        "car": 1200.0,
        "trailer": 600.0,
        "bus": 3200.0,
    }

    AGE_MULTIPLIERS = {
        (0, 2): 1.0,
        (3, 5): 1.1,
        (6, 10): 1.3,
        (11, 15): 1.5,
        (16, 100): 1.8,
    }

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"vehicle_id", "vehicle_type", "vehicle_age_years", "coverage_type"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("vehicle_id", "")) > 50:
            raise ValidationError("vehicle_id too long (max 50)")
        if len(data.get("vehicle_type", "")) > 30:
            raise ValidationError("vehicle_type too long (max 30)")
        if len(data.get("coverage_type", "")) > 50:
            raise ValidationError("coverage_type too long (max 50)")
        age = data.get("vehicle_age_years", 0)
        if not isinstance(age, (int, float)) or age < 0:
            raise ValidationError("vehicle_age_years cannot be negative")
        if len(data.get("driver_id", "")) > 50:
            raise ValidationError("driver_id too long (max 50)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        return {
            "vehicle_id",
            "vehicle_type",
            "vehicle_age_years",
            "coverage_type",
            "driver_id",
            "driver_experience_years",
            "accident_count",
            "violation_count",
            "annual_mileage_km",
            "vehicle_value",
            "deductible",
            "premium_calculated",
            "risk_score",
            "discount_pct",
            "notes",
            "tags",
        }

    def _get_age_multiplier(self, age: float) -> float:
        for (low, high), mult in self.AGE_MULTIPLIERS.items():
            if low <= age <= high:
                return mult
        return 1.8

    def calculate_premium(self, policy_id: str) -> dict:
        """Calculate insurance premium based on risk factors."""
        item = self.get(policy_id)
        if not item:
            raise NotFoundError(f"Policy {policy_id} not found")
        vtype = item.get("vehicle_type", "car")
        base_rate = self.BASE_RATES.get(vtype, 1500.0)
        age = item.get("vehicle_age_years", 0)
        if not isinstance(age, (int, float)):
            age = 0
        age_mult = self._get_age_multiplier(age)
        accidents = item.get("accident_count", 0)
        if not isinstance(accidents, (int, float)):
            accidents = 0
        accident_surcharge = accidents * 0.15
        violations = item.get("violation_count", 0)
        if not isinstance(violations, (int, float)):
            violations = 0
        violation_surcharge = violations * 0.08
        mileage = item.get("annual_mileage_km", 20000)
        if not isinstance(mileage, (int, float)):
            mileage = 20000
        mileage_factor = 1.0
        if mileage > 50000:
            mileage_factor = 1.3
        elif mileage > 30000:
            mileage_factor = 1.15
        elif mileage < 10000:
            mileage_factor = 0.9
        experience = item.get("driver_experience_years", 0)
        if not isinstance(experience, (int, float)):
            experience = 0
        experience_discount = min(experience * 0.02, 0.20)
        risk_score = (
            age_mult * 20
            + (1 + accident_surcharge) * 30
            + (1 + violation_surcharge) * 20
            + mileage_factor * 15
            - experience_discount * 15
        )
        risk_score = max(0, min(100, risk_score))
        raw_premium = base_rate * age_mult * mileage_factor * (1 + accident_surcharge + violation_surcharge)
        discount_pct = item.get("discount_pct", 0)
        if not isinstance(discount_pct, (int, float)):
            discount_pct = 0
        final_premium = raw_premium * (1 - discount_pct / 100) * (1 - experience_discount)
        deductible = item.get("deductible", 500)
        if isinstance(deductible, (int, float)) and deductible > 0:
            deductible_adjustment = max(0.85, 1 - (deductible / 10000))
            final_premium *= deductible_adjustment
        monthly = final_premium / 12
        return {
            "policy_id": policy_id,
            "base_rate": round(base_rate, 2),
            "age_multiplier": round(age_mult, 2),
            "mileage_factor": round(mileage_factor, 2),
            "accident_surcharge_pct": round(accident_surcharge * 100, 1),
            "violation_surcharge_pct": round(violation_surcharge * 100, 1),
            "experience_discount_pct": round(experience_discount * 100, 1),
            "risk_score": round(risk_score, 2),
            "raw_premium": round(raw_premium, 2),
            "final_annual_premium": round(final_premium, 2),
            "monthly_premium": round(monthly, 2),
        }

    def calculate_fleet_total_premium(self) -> dict:
        """Sum premiums across the entire fleet."""
        items = self.list_unbound()
        total = 0.0
        by_type: dict[str, float] = {}
        for item in items:
            vtype = item.get("vehicle_type", "unknown")
            base = self.BASE_RATES.get(vtype, 1500.0)
            age = item.get("vehicle_age_years", 0)
            if not isinstance(age, (int, float)):
                age = 0
            mult = self._get_age_multiplier(age)
            est = base * mult
            total += est
            by_type[vtype] = by_type.get(vtype, 0) + est
        return {
            "total_estimated_premium": round(total, 2),
            "vehicle_count": len(items),
            "by_vehicle_type": {k: round(v, 2) for k, v in by_type.items()},
        }

    def get_high_risk_policies(self, threshold: float = 70.0) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if isinstance(i.get("risk_score"), (int, float)) and i["risk_score"] >= threshold]

    def update_risk_factors(self, policy_id: str, accident_count: int, violation_count: int) -> dict:
        if accident_count < 0:
            raise ValidationError("Accident count cannot be negative")
        if violation_count < 0:
            raise ValidationError("Violation count cannot be negative")
        with self._guarded_write("update_risk_factors", policy_id) as items:
            item = next((i for i in items if i["id"] == policy_id), None)
            if not item:
                raise NotFoundError(f"Policy {policy_id} not found")
            item["accident_count"] = accident_count
            item["violation_count"] = violation_count
            item["updated_at"] = current_timestamp()
        self._audit(
            "update_risk_factors", policy_id, {"accident_count": accident_count, "violation_count": violation_count}
        )
        return item
