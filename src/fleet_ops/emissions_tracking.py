"""Domain manager for emissions records."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class EmissionsTrackingManager(BaseManager):
    """Manager for emissions records operations."""

    COLLECTION_NAME = "emissions_records"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"vehicle_id", "fuel_type", "distance_km"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(str(data.get("vehicle_id", ""))) > 50:
            raise ValidationError("vehicle_id too long (max 50)")
        if len(str(data.get("fuel_type", ""))) > 30:
            raise ValidationError("fuel_type too long (max 30)")
        if len(str(data.get("emission_standard", ""))) > 30:
            raise ValidationError("emission_standard too long (max 30)")
        if len(str(data.get("notes", ""))) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        return {
            "distance_km",
            "test_date",
            "vehicle_id",
            "notes",
            "fuel_consumed",
            "co2_override",
            "emission_standard",
            "fuel_type",
        }

    def calculate_emissions(self, record_id: str) -> dict:
        """Calculate CO2 emissions based on fuel type and consumption."""
        co2_factors = {
            "diesel": 2.68,
            "gasoline": 2.31,
            "cng": 2.75,
            "lng": 2.75,
            "electric": 0.0,
            "biodiesel_b20": 2.14,
            "propane": 1.51,
        }
        with self._guarded_write("calculate_emissions", record_id) as items:
            record = next((r for r in items if r["id"] == record_id), None)
            if not record:
                raise NotFoundError(f"Record {record_id} not found")
            fuel_type = record.get("fuel_type", "diesel")
            factor = co2_factors.get(fuel_type, 2.68)
            fuel_consumed = record.get("fuel_consumed", 0)
            distance = record.get("distance_km", 0)
            if record.get("co2_override"):
                co2_kg = record["co2_override"]
            elif fuel_consumed > 0:
                co2_kg = fuel_consumed * factor
            else:
                default_consumption = distance * 0.35
                co2_kg = default_consumption * factor
            co2_per_km = co2_kg / max(distance, 1)
            record["co2_kg"] = round(co2_kg, 3)
            record["co2_per_km"] = round(co2_per_km, 4)
            record["emission_factor"] = factor
            record["updated_at"] = current_timestamp()
        self._audit("calculate_emissions", record_id, {"co2_kg": record["co2_kg"]})
        return record

    def get_fleet_carbon_footprint(self, year: int | None = None) -> dict:
        """Calculate the fleet-wide carbon footprint."""
        records = self.list_unbound()
        if year:
            records = [r for r in records if str(year) in r.get("created_at", "")]
        total_co2 = sum(r.get("co2_kg", 0) for r in records)
        total_distance = sum(r.get("distance_km", 0) for r in records)
        total_fuel = sum(r.get("fuel_consumed", 0) for r in records)
        by_fuel: dict[str, dict] = {}
        for r in records:
            ft = r.get("fuel_type", "unknown")
            if ft not in by_fuel:
                by_fuel[ft] = {"records": 0, "co2_kg": 0.0, "distance_km": 0.0}
            by_fuel[ft]["records"] += 1
            by_fuel[ft]["co2_kg"] = round(by_fuel[ft]["co2_kg"] + r.get("co2_kg", 0), 3)
            by_fuel[ft]["distance_km"] = round(by_fuel[ft]["distance_km"] + r.get("distance_km", 0), 1)
        co2_tonnes = total_co2 / 1000
        trees_equivalent = co2_tonnes * 45
        return {
            "total_records": len(records),
            "total_co2_kg": round(total_co2, 2),
            "total_co2_tonnes": round(co2_tonnes, 3),
            "total_distance_km": round(total_distance, 1),
            "total_fuel_consumed": round(total_fuel, 2),
            "avg_co2_per_km": round(total_co2 / max(total_distance, 1), 4),
            "trees_to_offset": round(trees_equivalent, 0),
            "by_fuel_type": by_fuel,
        }

    def check_emission_compliance(self, vehicle_id: str, standard: str = "euro6") -> dict:
        """Check if a vehicle meets emission standards."""
        if len(vehicle_id) > 50:
            raise ValidationError("vehicle_id too long (max 50)")
        limits = {
            "euro4": {"co2_per_km": 2.5, "nox_limit": 0.25},
            "euro5": {"co2_per_km": 2.0, "nox_limit": 0.18},
            "euro6": {"co2_per_km": 1.5, "nox_limit": 0.08},
            "epa_2010": {"co2_per_km": 1.8, "nox_limit": 0.20},
        }
        if standard not in limits:
            raise ValidationError(f"Unknown standard: {standard}")
        records = self.list_unbound()
        vehicle_records = [r for r in records if r.get("vehicle_id") == vehicle_id]
        if not vehicle_records:
            return {"vehicle_id": vehicle_id, "status": "no_data"}
        avg_co2 = sum(r.get("co2_per_km", 0) for r in vehicle_records) / len(vehicle_records)
        limit = limits[standard]
        compliant = avg_co2 <= limit["co2_per_km"]
        return {
            "vehicle_id": vehicle_id,
            "standard": standard,
            "avg_co2_per_km": round(avg_co2, 4),
            "limit_co2_per_km": limit["co2_per_km"],
            "compliant": compliant,
            "margin": round(limit["co2_per_km"] - avg_co2, 4),
            "records_analyzed": len(vehicle_records),
        }

    def get_emission_trends(self, months: int = 12) -> dict:
        """Analyze emission trends over time."""
        if months < 1 or months > 120:
            raise ValidationError("months must be between 1 and 120")
        records = self.list_unbound()
        monthly: dict[str, dict] = {}
        for r in records:
            month_key = r.get("created_at", "")[:7]
            if month_key:
                if month_key not in monthly:
                    monthly[month_key] = {"co2_kg": 0.0, "distance_km": 0.0, "count": 0}
                monthly[month_key]["co2_kg"] += r.get("co2_kg", 0)
                monthly[month_key]["distance_km"] += r.get("distance_km", 0)
                monthly[month_key]["count"] += 1
        sorted_months = sorted(monthly.keys())[-months:]
        trend_data = []
        for m in sorted_months:
            d = monthly[m]
            trend_data.append(
                {
                    "month": m,
                    "co2_kg": round(d["co2_kg"], 2),
                    "distance_km": round(d["distance_km"], 1),
                    "co2_per_km": round(d["co2_kg"] / max(d["distance_km"], 1), 4),
                    "records": d["count"],
                }
            )
        if len(trend_data) >= 2:
            first_rate = trend_data[0]["co2_per_km"]
            last_rate = trend_data[-1]["co2_per_km"]
            improvement = round((first_rate - last_rate) / max(first_rate, 0.0001) * 100, 1)
        else:
            improvement = 0.0
        return {
            "months_analyzed": len(trend_data),
            "trend": trend_data,
            "improvement_pct": improvement,
            "direction": "improving" if improvement > 0 else "worsening" if improvement < 0 else "stable",
        }
