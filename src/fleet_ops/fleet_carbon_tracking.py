"""Fleet carbon emissions tracking and reporting."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetCarbonTrackingManager(BaseManager):
    """Fleet carbon emissions tracking and offset management."""

    COLLECTION_NAME = "fleet_carbon_tracking"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"vehicle_id", "reporting_period", "fuel_type"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("vehicle_id", "")) > 100:
            raise ValidationError("vehicle_id too long (max 100)")
        if len(data.get("reporting_period", "")) > 50:
            raise ValidationError("reporting_period too long (max 50)")
        if len(data.get("fuel_type", "")) > 50:
            raise ValidationError("fuel_type too long (max 50)")

    def _allowed_fields(self) -> set:
        return {
            "carbon_credits_purchased",
            "carbon_offset_cost",
            "co2_emissions_kg",
            "distance_km",
            "emission_factor",
            "emission_standard",
            "engine_type",
            "fuel_consumed_liters",
            "fuel_type",
            "idle_emissions_kg",
            "notes",
            "nox_emissions_g",
            "particulate_emissions_g",
            "reporting_period",
            "scope",
            "tags",
            "vehicle_id",
        }

    def emissions_summary(self) -> dict:
        """Summarize total fleet emissions."""
        items = self.list_unbound()
        total_co2 = 0.0
        total_nox = 0.0
        total_particulate = 0.0
        total_idle = 0.0
        total_fuel = 0.0
        by_fuel: dict[str, dict] = {}
        for item in items:
            co2 = float(item.get("co2_emissions_kg", 0))
            nox = float(item.get("nox_emissions_g", 0))
            pm = float(item.get("particulate_emissions_g", 0))
            idle = float(item.get("idle_emissions_kg", 0))
            fuel = float(item.get("fuel_consumed_liters", 0))
            fuel_type = item.get("fuel_type", "unknown")
            total_co2 += co2
            total_nox += nox
            total_particulate += pm
            total_idle += idle
            total_fuel += fuel
            if fuel_type not in by_fuel:
                by_fuel[fuel_type] = {
                    "co2": 0.0,
                    "fuel": 0.0,
                    "vehicles": 0,
                }
            by_fuel[fuel_type]["co2"] += co2
            by_fuel[fuel_type]["fuel"] += fuel
            by_fuel[fuel_type]["vehicles"] += 1
        fuel_summary: list[dict] = []
        for ft, data in by_fuel.items():
            fuel_summary.append(
                {
                    "fuel_type": ft,
                    "vehicles": data["vehicles"],
                    "total_co2_kg": round(data["co2"], 2),
                    "total_fuel_liters": round(data["fuel"], 2),
                    "co2_per_liter": (round(data["co2"] / data["fuel"], 3) if data["fuel"] > 0 else 0.0),
                }
            )
        return {
            "total_co2_kg": round(total_co2, 2),
            "total_nox_g": round(total_nox, 2),
            "total_particulate_g": round(total_particulate, 2),
            "total_idle_emissions_kg": round(total_idle, 2),
            "by_fuel_type": fuel_summary,
        }

    def carbon_offset_report(self) -> dict:
        """Report on carbon offset purchases."""
        items = self.list_unbound()
        total_credits = 0.0
        total_cost = 0.0
        total_emissions = 0.0
        offset_data: list[dict] = []
        for item in items:
            credits = float(item.get("carbon_credits_purchased", 0))
            cost = float(item.get("carbon_offset_cost", 0))
            co2 = float(item.get("co2_emissions_kg", 0))
            total_credits += credits
            total_cost += cost
            total_emissions += co2
            if credits > 0:
                offset_data.append(
                    {
                        "vehicle_id": item.get("vehicle_id", ""),
                        "credits": round(credits, 2),
                        "cost": round(cost, 2),
                        "emissions_kg": round(co2, 2),
                    }
                )
        net_emissions = round(total_emissions - total_credits, 2)
        return {
            "total_emissions_kg": round(total_emissions, 2),
            "total_credits_purchased": round(total_credits, 2),
            "net_emissions_kg": net_emissions,
            "total_offset_cost": round(total_cost, 2),
            "offset_purchases": offset_data[:10],
        }

    def emission_intensity(self) -> dict:
        """Calculate emission intensity per km."""
        items = self.list_unbound()
        intensities: list[dict] = []
        total_co2 = 0.0
        total_distance = 0.0
        for item in items:
            co2 = float(item.get("co2_emissions_kg", 0))
            distance = float(item.get("distance_km", 0))
            total_co2 += co2
            total_distance += distance
            if distance > 0:
                intensity = round(co2 / distance * 1000, 2)
                intensities.append(
                    {
                        "vehicle_id": item.get("vehicle_id", ""),
                        "fuel_type": item.get("fuel_type", ""),
                        "g_co2_per_km": intensity,
                        "distance_km": distance,
                    }
                )
        intensities.sort(key=lambda x: x["g_co2_per_km"], reverse=True)
        fleet_intensity = round(total_co2 / total_distance * 1000, 2) if total_distance > 0 else 0.0
        return {
            "fleet_g_co2_per_km": fleet_intensity,
            "highest_intensity": intensities[:5],
            "lowest_intensity": (intensities[-5:] if len(intensities) >= 5 else intensities),
        }

    def scope_analysis(self) -> dict:
        """Analyze emissions by scope (1, 2, 3)."""
        items = self.list_unbound()
        by_scope: dict[str, float] = {}
        for item in items:
            scope = item.get("scope", "scope_1")
            co2 = float(item.get("co2_emissions_kg", 0))
            by_scope[scope] = by_scope.get(scope, 0) + co2
        total = sum(by_scope.values())
        result: list[dict] = []
        for scope, amount in by_scope.items():
            result.append(
                {
                    "scope": scope,
                    "co2_kg": round(amount, 2),
                    "pct_of_total": (round(amount / total * 100, 1) if total > 0 else 0.0),
                }
            )
        return {
            "total_emissions_kg": round(total, 2),
            "by_scope": result,
        }

    def record_offset(self, record_id: str, credits: float, cost: float) -> dict:
        """Record carbon offset purchase."""
        if credits < 0:
            raise ValidationError("Credits cannot be negative")
        if cost < 0:
            raise ValidationError("Cost cannot be negative")
        with self._guarded_write("record_offset", record_id) as items:
            item = next((i for i in items if i["id"] == record_id), None)
            if not item:
                raise NotFoundError(f"Record {record_id} not found")
            existing = float(item.get("carbon_credits_purchased", 0))
            existing_cost = float(item.get("carbon_offset_cost", 0))
            item["carbon_credits_purchased"] = round(existing + credits, 2)
            item["carbon_offset_cost"] = round(existing_cost + cost, 2)
            item["updated_at"] = current_timestamp()
        self._audit(
            "record_offset",
            record_id,
            {"credits": credits, "cost": cost},
        )
        return item
