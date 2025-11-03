"""Fleet electrification and EV transition management."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetElectrificationManager(BaseManager):
    """Fleet electrification and EV transition management."""

    COLLECTION_NAME = "fleet_electrification"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"vehicle_id", "vehicle_type", "powertrain_type"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("vehicle_id", "")) > 100:
            raise ValidationError("vehicle_id too long (max 100)")
        if len(data.get("vehicle_type", "")) > 100:
            raise ValidationError("vehicle_type too long (max 100)")
        if len(data.get("powertrain_type", "")) > 50:
            raise ValidationError("powertrain_type too long (max 50)")
        valid_types = {"ice", "hybrid", "phev", "bev", "fcev"}
        if data.get("powertrain_type", "") not in valid_types:
            raise ValidationError(f"powertrain_type must be one of: {valid_types}")

    def _allowed_fields(self) -> set:
        return {
            "annual_fuel_cost",
            "annual_maintenance_cost",
            "battery_capacity_kwh",
            "battery_health_pct",
            "charge_cycles",
            "charging_cost_per_kwh",
            "charging_station_id",
            "co2_savings_kg",
            "daily_range_km",
            "energy_consumption_kwh_per_km",
            "incentives_received",
            "notes",
            "original_purchase_cost",
            "powertrain_type",
            "range_km",
            "replacement_cost",
            "tags",
            "total_energy_kwh",
            "vehicle_id",
            "vehicle_type",
        }

    def electrification_progress(self) -> dict:
        """Track fleet electrification transition progress."""
        items = self.list_unbound()
        by_powertrain: dict[str, int] = {}
        total_vehicles = len(items)
        for item in items:
            pt = item.get("powertrain_type", "unknown")
            by_powertrain[pt] = by_powertrain.get(pt, 0) + 1
        ev_count = by_powertrain.get("bev", 0) + by_powertrain.get("fcev", 0)
        hybrid_count = by_powertrain.get("hybrid", 0) + by_powertrain.get("phev", 0)
        ice_count = by_powertrain.get("ice", 0)
        electrification_pct = (
            round(
                (ev_count + hybrid_count * 0.5) / total_vehicles * 100,
                1,
            )
            if total_vehicles > 0
            else 0.0
        )
        return {
            "total_vehicles": total_vehicles,
            "fully_electric": ev_count,
            "hybrid": hybrid_count,
            "ice": ice_count,
            "electrification_pct": electrification_pct,
            "by_powertrain": by_powertrain,
        }

    def tco_comparison(self) -> dict:
        """Compare total cost of ownership across powertrain types."""
        items = self.list_unbound()
        by_type: dict[str, dict] = {}
        for item in items:
            pt = item.get("powertrain_type", "unknown")
            fuel = float(item.get("annual_fuel_cost", 0))
            maintenance = float(item.get("annual_maintenance_cost", 0))
            purchase = float(item.get("original_purchase_cost", 0))
            incentives = float(item.get("incentives_received", 0))
            if pt not in by_type:
                by_type[pt] = {
                    "count": 0,
                    "total_fuel": 0.0,
                    "total_maintenance": 0.0,
                    "total_purchase": 0.0,
                    "total_incentives": 0.0,
                }
            by_type[pt]["count"] += 1
            by_type[pt]["total_fuel"] += fuel
            by_type[pt]["total_maintenance"] += maintenance
            by_type[pt]["total_purchase"] += purchase
            by_type[pt]["total_incentives"] += incentives
        comparison: list[dict] = []
        for pt, data in by_type.items():
            count = data["count"]
            avg_fuel = round(data["total_fuel"] / count, 2)
            avg_maint = round(data["total_maintenance"] / count, 2)
            avg_purchase = round(data["total_purchase"] / count, 2)
            avg_incentives = round(data["total_incentives"] / count, 2)
            annual_operating = avg_fuel + avg_maint
            five_year_tco = round(
                avg_purchase + annual_operating * 5 - avg_incentives,
                2,
            )
            comparison.append(
                {
                    "powertrain": pt,
                    "vehicles": count,
                    "avg_annual_fuel": avg_fuel,
                    "avg_annual_maintenance": avg_maint,
                    "avg_purchase_price": avg_purchase,
                    "avg_incentives": avg_incentives,
                    "avg_annual_operating": round(annual_operating, 2),
                    "five_year_tco": five_year_tco,
                }
            )
        comparison.sort(key=lambda x: x["five_year_tco"])
        return {"comparison": comparison}

    def battery_health_report(self) -> dict:
        """Report on battery health across EV fleet."""
        items = self.list_unbound()
        ev_items = [i for i in items if i.get("powertrain_type") in ("bev", "phev", "fcev")]
        healths: list[float] = []
        degraded: list[dict] = []
        total_cycles = 0
        for item in ev_items:
            health = float(item.get("battery_health_pct", 0))
            cycles = int(item.get("charge_cycles", 0))
            capacity = float(item.get("battery_capacity_kwh", 0))
            if health > 0:
                healths.append(health)
            total_cycles += cycles
            if 0 < health < 80:
                degraded.append(
                    {
                        "vehicle_id": item.get("vehicle_id", ""),
                        "battery_health_pct": health,
                        "charge_cycles": cycles,
                        "capacity_kwh": capacity,
                    }
                )
        avg_health = round(sum(healths) / len(healths), 1) if healths else 0.0
        degraded.sort(key=lambda x: x["battery_health_pct"])
        return {
            "ev_vehicles": len(ev_items),
            "avg_battery_health": avg_health,
            "total_charge_cycles": total_cycles,
            "degraded_batteries": degraded[:5],
            "needs_replacement": len(degraded),
        }

    def emissions_savings(self) -> dict:
        """Calculate emissions savings from electrification."""
        items = self.list_unbound()
        total_co2_saved = 0.0
        total_energy = 0.0
        by_type: dict[str, float] = {}
        for item in items:
            co2 = float(item.get("co2_savings_kg", 0))
            energy = float(item.get("total_energy_kwh", 0))
            pt = item.get("powertrain_type", "unknown")
            total_co2_saved += co2
            total_energy += energy
            by_type[pt] = by_type.get(pt, 0) + co2
        trees_equivalent = round(total_co2_saved / 21.77, 1)
        return {
            "total_co2_saved_kg": round(total_co2_saved, 2),
            "total_co2_saved_tons": round(total_co2_saved / 1000, 2),
            "total_energy_consumed_kwh": round(total_energy, 2),
            "trees_equivalent": trees_equivalent,
            "savings_by_powertrain": {k: round(v, 2) for k, v in by_type.items()},
        }

    def set_range(self, record_id: str, range_km: float) -> dict:
        """Update vehicle range after assessment."""
        if range_km < 0:
            raise ValidationError("Range cannot be negative")
        with self._guarded_write("set_range", record_id) as items:
            item = next(
                (i for i in items if i["id"] == record_id),
                None,
            )
            if not item:
                raise NotFoundError(f"Vehicle record {record_id} not found")
            item["range_km"] = range_km
            item["updated_at"] = current_timestamp()
        self._audit(
            "set_range",
            record_id,
            {"range_km": range_km},
        )
        return item
