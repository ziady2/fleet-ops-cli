"""Fleet domain module: FleetFleetValuationManager."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetFleetValuationManager(BaseManager):
    """Manager for fleet market value estimation and depreciation curve analysis."""

    COLLECTION_NAME = "fleet_fleet_valuation"

    DEPRECIATION_CURVES = {
        "truck": {"year_1": 0.20, "year_2_5": 0.12, "year_6_10": 0.08, "year_11_plus": 0.05},
        "van": {"year_1": 0.25, "year_2_5": 0.14, "year_6_10": 0.09, "year_11_plus": 0.06},
        "car": {"year_1": 0.30, "year_2_5": 0.15, "year_6_10": 0.10, "year_11_plus": 0.07},
        "trailer": {"year_1": 0.10, "year_2_5": 0.07, "year_6_10": 0.05, "year_11_plus": 0.03},
        "bus": {"year_1": 0.18, "year_2_5": 0.10, "year_6_10": 0.07, "year_11_plus": 0.04},
    }

    CONDITION_MULTIPLIERS = {
        "excellent": 1.15,
        "good": 1.00,
        "fair": 0.85,
        "poor": 0.65,
        "salvage": 0.30,
    }

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"vehicle_id", "vehicle_type", "purchase_price", "purchase_year"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("vehicle_id", "")) > 50:
            raise ValidationError("vehicle_id too long (max 50)")
        if len(data.get("vehicle_type", "")) > 30:
            raise ValidationError("vehicle_type too long (max 30)")
        price = data.get("purchase_price", 0)
        if not isinstance(price, (int, float)) or price <= 0:
            raise ValidationError("purchase_price must be positive")
        year = data.get("purchase_year", 0)
        if not isinstance(year, (int, float)) or year < 1990:
            raise ValidationError("purchase_year must be 1990 or later")
        if len(data.get("make", "")) > 100:
            raise ValidationError("make too long (max 100)")
        if len(data.get("model", "")) > 100:
            raise ValidationError("model too long (max 100)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        return {
            "vehicle_id",
            "vehicle_type",
            "purchase_price",
            "purchase_year",
            "make",
            "model",
            "mileage_km",
            "condition",
            "market_value_override",
            "last_appraisal_date",
            "notes",
            "tags",
        }

    def _get_depreciation_rate(self, vehicle_type: str, age_years: int) -> float:
        """Get annual depreciation rate based on vehicle type and age."""
        curve = self.DEPRECIATION_CURVES.get(vehicle_type, self.DEPRECIATION_CURVES["truck"])
        if age_years <= 1:
            return curve["year_1"]
        elif age_years <= 5:
            return curve["year_2_5"]
        elif age_years <= 10:
            return curve["year_6_10"]
        else:
            return curve["year_11_plus"]

    def estimate_current_value(self, record_id: str, current_year: int = 2025) -> dict:
        """Estimate current market value using depreciation curves."""
        item = self.get(record_id)
        if not item:
            raise NotFoundError(f"Record {record_id} not found")
        purchase_price = item.get("purchase_price", 0)
        purchase_year = item.get("purchase_year", current_year)
        vtype = item.get("vehicle_type", "truck")
        condition = item.get("condition", "good")
        mileage = item.get("mileage_km", 0)
        if not isinstance(purchase_price, (int, float)) or purchase_price <= 0:
            return {"record_id": record_id, "error": "Invalid purchase price"}
        if not isinstance(purchase_year, (int, float)):
            purchase_year = current_year
        age = current_year - int(purchase_year)
        if age < 0:
            age = 0
        value = purchase_price
        yearly_values = [round(value, 2)]
        for yr in range(1, age + 1):
            rate = self._get_depreciation_rate(vtype, yr)
            value *= 1 - rate
            yearly_values.append(round(value, 2))
        cond_mult = self.CONDITION_MULTIPLIERS.get(condition, 1.0)
        value *= cond_mult
        mileage_adjustment = 1.0
        if isinstance(mileage, (int, float)) and mileage > 0:
            avg_annual_km = 20000
            expected_mileage = avg_annual_km * max(age, 1)
            mileage_ratio = mileage / expected_mileage
            if mileage_ratio > 1.3:
                mileage_adjustment = 0.90
            elif mileage_ratio > 1.1:
                mileage_adjustment = 0.95
            elif mileage_ratio < 0.7:
                mileage_adjustment = 1.05
        value *= mileage_adjustment
        total_depreciation = purchase_price - value
        depreciation_pct = (total_depreciation / purchase_price * 100) if purchase_price > 0 else 0
        annual_depreciation = total_depreciation / age if age > 0 else 0
        return {
            "record_id": record_id,
            "purchase_price": round(purchase_price, 2),
            "age_years": age,
            "condition": condition,
            "condition_multiplier": cond_mult,
            "mileage_adjustment": round(mileage_adjustment, 3),
            "estimated_current_value": round(value, 2),
            "total_depreciation": round(total_depreciation, 2),
            "depreciation_pct": round(depreciation_pct, 2),
            "annual_avg_depreciation": round(annual_depreciation, 2),
            "value_by_year": yearly_values,
        }

    def get_fleet_total_value(self, current_year: int = 2025) -> dict:
        """Calculate total fleet market value."""
        items = self.list_unbound()
        total_purchase = 0.0
        total_current = 0.0
        by_type: dict[str, dict[str, float]] = {}
        for item in items:
            pp = item.get("purchase_price", 0)
            py = item.get("purchase_year", current_year)
            vtype = item.get("vehicle_type", "truck")
            cond = item.get("condition", "good")
            if not isinstance(pp, (int, float)) or pp <= 0:
                continue
            if not isinstance(py, (int, float)):
                py = current_year
            age = max(0, current_year - int(py))
            value = pp
            for yr in range(1, age + 1):
                rate = self._get_depreciation_rate(vtype, yr)
                value *= 1 - rate
            cond_mult = self.CONDITION_MULTIPLIERS.get(cond, 1.0)
            value *= cond_mult
            total_purchase += pp
            total_current += value
            if vtype not in by_type:
                by_type[vtype] = {"count": 0, "purchase_value": 0.0, "current_value": 0.0}
            by_type[vtype]["count"] += 1
            by_type[vtype]["purchase_value"] += pp
            by_type[vtype]["current_value"] += value
        total_depreciation = total_purchase - total_current
        retention_pct = (total_current / total_purchase * 100) if total_purchase > 0 else 0
        return {
            "vehicle_count": len(items),
            "total_purchase_value": round(total_purchase, 2),
            "total_current_value": round(total_current, 2),
            "total_depreciation": round(total_depreciation, 2),
            "value_retention_pct": round(retention_pct, 2),
            "by_vehicle_type": {
                k: {kk: round(vv, 2) if isinstance(vv, float) else vv for kk, vv in v.items()}
                for k, v in by_type.items()
            },
        }

    def get_vehicles_below_value(self, threshold: float = 5000.0) -> list[dict]:
        items = self.list_unbound()
        return [
            i
            for i in items
            if isinstance(i.get("market_value_override"), (int, float)) and i["market_value_override"] < threshold
        ]

    def appraise_vehicle(self, record_id: str, market_value: float) -> dict:
        if market_value < 0:
            raise ValidationError("Market value cannot be negative")
        with self._guarded_write("appraise_vehicle", record_id) as items:
            item = next((i for i in items if i["id"] == record_id), None)
            if not item:
                raise NotFoundError(f"Record {record_id} not found")
            item["market_value_override"] = market_value
            item["last_appraisal_date"] = current_timestamp()
            item["updated_at"] = current_timestamp()
        self._audit("appraise_vehicle", record_id, {"market_value": market_value})
        return item
