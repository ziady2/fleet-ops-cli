"""Fleet refrigeration monitoring and cold chain management."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetRefrigerationMonitoringManager(BaseManager):
    """Fleet refrigeration unit monitoring and cold chain compliance."""

    COLLECTION_NAME = "fleet_refrigeration_monitoring"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"unit_id", "vehicle_id", "cargo_type"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("unit_id", "")) > 100:
            raise ValidationError("unit_id too long (max 100)")
        if len(data.get("vehicle_id", "")) > 100:
            raise ValidationError("vehicle_id too long (max 100)")
        if len(data.get("cargo_type", "")) > 100:
            raise ValidationError("cargo_type too long (max 100)")

    def _allowed_fields(self) -> set:
        return {
            "alarm_count",
            "cargo_type",
            "compressor_hours",
            "current_temp_c",
            "door_open_events",
            "energy_consumption_kwh",
            "fuel_consumption_lph",
            "humidity_pct",
            "last_maintenance_date",
            "max_temp_c",
            "min_temp_c",
            "notes",
            "set_point_c",
            "tags",
            "temp_excursion_count",
            "unit_id",
            "vehicle_id",
        }

    def temperature_overview(self) -> dict:
        """Overview of refrigeration temperature compliance."""
        items = self.list_unbound()
        in_range = 0
        out_of_range = 0
        total_excursions = 0
        by_cargo: dict[str, dict] = {}
        for item in items:
            current = float(item.get("current_temp_c", 0))
            set_point = float(item.get("set_point_c", 0))
            excursions = int(item.get("temp_excursion_count", 0))
            cargo = item.get("cargo_type", "general")
            total_excursions += excursions
            tolerance = 3.0
            if abs(current - set_point) <= tolerance:
                in_range += 1
            else:
                out_of_range += 1
            if cargo not in by_cargo:
                by_cargo[cargo] = {"count": 0, "excursions": 0}
            by_cargo[cargo]["count"] += 1
            by_cargo[cargo]["excursions"] += excursions
        result: list[dict] = []
        for cargo, data in by_cargo.items():
            result.append(
                {
                    "cargo_type": cargo,
                    "units": data["count"],
                    "excursions": data["excursions"],
                }
            )
        total = len(items)
        return {
            "total_units": total,
            "in_range": in_range,
            "out_of_range": out_of_range,
            "compliance_pct": (round(in_range / total * 100, 1) if total > 0 else 0.0),
            "total_excursions": total_excursions,
            "by_cargo_type": result,
        }

    def energy_consumption(self) -> dict:
        """Analyze refrigeration energy consumption."""
        items = self.list_unbound()
        total_energy = 0.0
        total_fuel = 0.0
        consumption_data: list[dict] = []
        for item in items:
            energy = float(item.get("energy_consumption_kwh", 0))
            fuel = float(item.get("fuel_consumption_lph", 0))
            total_energy += energy
            total_fuel += fuel
            if energy > 0 or fuel > 0:
                consumption_data.append(
                    {
                        "unit_id": item.get("unit_id", ""),
                        "energy_kwh": round(energy, 2),
                        "fuel_lph": round(fuel, 2),
                    }
                )
        consumption_data.sort(key=lambda x: x["energy_kwh"], reverse=True)
        return {
            "total_energy_kwh": round(total_energy, 2),
            "total_fuel_lph": round(total_fuel, 2),
            "highest_consumption": consumption_data[:10],
        }

    def compressor_analysis(self) -> dict:
        """Analyze compressor runtime and maintenance needs."""
        items = self.list_unbound()
        compressor_hours: list[float] = []
        needs_maintenance: list[dict] = []
        for item in items:
            hours = float(item.get("compressor_hours", 0))
            last_maint = item.get("last_maintenance_date", "")
            if hours > 0:
                compressor_hours.append(hours)
                if hours > 5000:
                    needs_maintenance.append(
                        {
                            "unit_id": item.get("unit_id", ""),
                            "compressor_hours": hours,
                            "last_maintenance": last_maint,
                        }
                    )
        needs_maintenance.sort(key=lambda x: x["compressor_hours"], reverse=True)
        return {
            "avg_compressor_hours": (
                round(sum(compressor_hours) / len(compressor_hours), 1) if compressor_hours else 0.0
            ),
            "units_needing_service": len(needs_maintenance),
            "highest_hours": needs_maintenance[:10],
        }

    def door_event_analysis(self) -> dict:
        """Analyze door open events and their impact."""
        items = self.list_unbound()
        total_events = 0
        by_cargo: dict[str, int] = {}
        for item in items:
            events = int(item.get("door_open_events", 0))
            cargo = item.get("cargo_type", "general")
            total_events += events
            by_cargo[cargo] = by_cargo.get(cargo, 0) + events
        return {
            "total_door_events": total_events,
            "by_cargo_type": by_cargo,
        }

    def record_excursion(self, unit_id: str, temp_c: float) -> dict:
        """Record a temperature excursion event."""
        with self._guarded_write("record_excursion", unit_id) as items:
            item = next((i for i in items if i["id"] == unit_id), None)
            if not item:
                raise NotFoundError(f"Unit {unit_id} not found")
            current_count = int(item.get("temp_excursion_count", 0))
            item["temp_excursion_count"] = current_count + 1
            item["current_temp_c"] = temp_c
            item["alarm_count"] = int(item.get("alarm_count", 0)) + 1
            item["updated_at"] = current_timestamp()
        self._audit("record_excursion", unit_id, {"temp_c": temp_c})
        return item
