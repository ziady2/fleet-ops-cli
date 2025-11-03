"""Fleet domain module: FleetCarbonOffsetManager."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetCarbonOffsetManager(BaseManager):
    """Manager for fleet carbon emissions and offset calculations."""

    COLLECTION_NAME = "fleet_carbon_offset"

    EMISSION_FACTORS_KG_PER_LITER = {
        "diesel": 2.68,
        "gasoline": 2.31,
        "lpg": 1.51,
        "cng": 2.75,
        "biodiesel": 1.34,
    }

    OFFSET_PRICE_PER_TON = 25.0

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"vehicle_id", "fuel_type", "fuel_consumed_liters", "period"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("vehicle_id", "")) > 50:
            raise ValidationError("vehicle_id too long (max 50)")
        if len(data.get("fuel_type", "")) > 30:
            raise ValidationError("fuel_type too long (max 30)")
        fuel = data.get("fuel_consumed_liters", 0)
        if not isinstance(fuel, (int, float)) or fuel < 0:
            raise ValidationError("fuel_consumed_liters cannot be negative")
        if len(data.get("period", "")) > 20:
            raise ValidationError("period too long (max 20)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        return {
            "vehicle_id",
            "fuel_type",
            "fuel_consumed_liters",
            "period",
            "distance_km",
            "co2_kg",
            "offset_purchased",
            "offset_cost",
            "carbon_credits",
            "reduction_target_pct",
            "actual_reduction_pct",
            "notes",
            "tags",
        }

    def calculate_emissions(self, record_id: str) -> dict:
        """Calculate CO2 emissions from fuel consumption."""
        item = self.get(record_id)
        if not item:
            raise NotFoundError(f"Record {record_id} not found")
        fuel_type = item.get("fuel_type", "diesel")
        fuel_liters = item.get("fuel_consumed_liters", 0)
        distance = item.get("distance_km", 0)
        if not isinstance(fuel_liters, (int, float)):
            fuel_liters = 0
        if not isinstance(distance, (int, float)):
            distance = 0
        factor = self.EMISSION_FACTORS_KG_PER_LITER.get(fuel_type, 2.68)
        co2_kg = fuel_liters * factor
        co2_tons = co2_kg / 1000
        offset_cost = co2_tons * self.OFFSET_PRICE_PER_TON
        co2_per_km = co2_kg / distance if distance > 0 else 0.0
        co2_per_liter = factor
        return {
            "record_id": record_id,
            "fuel_type": fuel_type,
            "fuel_consumed_liters": round(fuel_liters, 2),
            "emission_factor_kg_per_l": factor,
            "co2_kg": round(co2_kg, 2),
            "co2_tons": round(co2_tons, 4),
            "offset_cost_usd": round(offset_cost, 2),
            "co2_per_km": round(co2_per_km, 4),
            "co2_per_liter": co2_per_liter,
        }

    def calculate_fleet_carbon_footprint(self) -> dict:
        """Total fleet emissions and offset costs."""
        items = self.list_unbound()
        total_co2_kg = 0.0
        total_fuel = 0.0
        total_distance = 0.0
        by_fuel: dict[str, float] = {}
        for item in items:
            ft = item.get("fuel_type", "diesel")
            fl = item.get("fuel_consumed_liters", 0)
            dist = item.get("distance_km", 0)
            if not isinstance(fl, (int, float)):
                continue
            factor = self.EMISSION_FACTORS_KG_PER_LITER.get(ft, 2.68)
            co2 = fl * factor
            total_co2_kg += co2
            total_fuel += fl
            by_fuel[ft] = by_fuel.get(ft, 0) + co2
            if isinstance(dist, (int, float)):
                total_distance += dist
        total_tons = total_co2_kg / 1000
        offset_cost = total_tons * self.OFFSET_PRICE_PER_TON
        intensity = total_co2_kg / total_distance if total_distance > 0 else 0.0
        return {
            "total_co2_kg": round(total_co2_kg, 2),
            "total_co2_tons": round(total_tons, 4),
            "total_fuel_liters": round(total_fuel, 2),
            "total_offset_cost_usd": round(offset_cost, 2),
            "co2_intensity_kg_per_km": round(intensity, 4),
            "emissions_by_fuel_type": {k: round(v, 2) for k, v in by_fuel.items()},
            "record_count": len(items),
        }

    def get_vehicles_above_emission_target(self, target_kg_per_km: float = 0.5) -> list[dict]:
        """Vehicles exceeding emission intensity target."""
        items = self.list_unbound()
        result = []
        for item in items:
            fuel = item.get("fuel_consumed_liters", 0)
            dist = item.get("distance_km", 0)
            ft = item.get("fuel_type", "diesel")
            if not isinstance(fuel, (int, float)) or not isinstance(dist, (int, float)) or dist <= 0:
                continue
            factor = self.EMISSION_FACTORS_KG_PER_LITER.get(ft, 2.68)
            intensity = (fuel * factor) / dist
            if intensity > target_kg_per_km:
                result.append(item)
        return result

    def purchase_offset(self, record_id: str, credits: int) -> dict:
        if credits <= 0:
            raise ValidationError("Credits must be positive")
        with self._guarded_write("purchase_offset", record_id) as items:
            item = next((i for i in items if i["id"] == record_id), None)
            if not item:
                raise NotFoundError(f"Record {record_id} not found")
            item["offset_purchased"] = True
            item["carbon_credits"] = credits
            item["offset_cost"] = credits * self.OFFSET_PRICE_PER_TON
            item["updated_at"] = current_timestamp()
        self._audit("purchase_offset", record_id, {"credits": credits})
        return item
