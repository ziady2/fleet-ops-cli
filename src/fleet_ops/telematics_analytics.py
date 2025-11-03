"""Advanced telematics analytics and insights."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class TelematicsAnalyticsManager(BaseManager):
    """Advanced telematics analytics and fleet insights."""

    COLLECTION_NAME = "telematics_analytics"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"vehicle_id", "recording_period", "data_source"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("vehicle_id", "")) > 100:
            raise ValidationError("vehicle_id too long (max 100)")
        if len(data.get("recording_period", "")) > 50:
            raise ValidationError("recording_period too long (max 50)")
        if len(data.get("data_source", "")) > 200:
            raise ValidationError("data_source too long (max 200)")

    def _allowed_fields(self) -> set:
        return {
            "avg_engine_load_pct",
            "avg_rpm",
            "avg_speed_kmh",
            "battery_voltage",
            "coolant_temp_celsius",
            "data_points_count",
            "data_source",
            "diagnostic_codes",
            "engine_hours",
            "fuel_consumption_lph",
            "geo_coordinates",
            "harsh_events_count",
            "idle_time_pct",
            "max_speed_kmh",
            "notes",
            "odometer_km",
            "recording_period",
            "signal_quality_pct",
            "tags",
            "total_distance_km",
            "vehicle_id",
        }

    def fleet_driving_patterns(self) -> dict:
        """Analyze driving patterns across the fleet."""
        items = self.list_unbound()
        total_distance = 0.0
        total_idle_pct = 0.0
        total_harsh = 0
        speeds: list[float] = []
        by_vehicle: dict[str, dict] = {}
        for item in items:
            vid = item.get("vehicle_id", "")
            distance = float(item.get("total_distance_km", 0))
            avg_speed = float(item.get("avg_speed_kmh", 0))
            max_speed = float(item.get("max_speed_kmh", 0))
            idle = float(item.get("idle_time_pct", 0))
            harsh = int(item.get("harsh_events_count", 0))
            total_distance += distance
            total_idle_pct += idle
            total_harsh += harsh
            if avg_speed > 0:
                speeds.append(avg_speed)
            if vid not in by_vehicle:
                by_vehicle[vid] = {
                    "distance": 0.0,
                    "max_speed": 0.0,
                    "harsh": 0,
                    "records": 0,
                }
            by_vehicle[vid]["distance"] += distance
            by_vehicle[vid]["harsh"] += harsh
            by_vehicle[vid]["records"] += 1
            if max_speed > by_vehicle[vid]["max_speed"]:
                by_vehicle[vid]["max_speed"] = max_speed
        fleet_avg_speed = round(sum(speeds) / len(speeds), 1) if speeds else 0.0
        fleet_avg_idle = round(total_idle_pct / len(items), 1) if items else 0.0
        top_mileage = sorted(
            [
                {
                    "vehicle_id": k,
                    "distance_km": round(v["distance"], 1),
                    "harsh_events": v["harsh"],
                }
                for k, v in by_vehicle.items()
            ],
            key=lambda x: x["distance_km"],
            reverse=True,
        )[:10]
        return {
            "total_distance_km": round(total_distance, 1),
            "fleet_avg_speed_kmh": fleet_avg_speed,
            "fleet_avg_idle_pct": fleet_avg_idle,
            "total_harsh_events": total_harsh,
            "top_mileage_vehicles": top_mileage,
        }

    def engine_diagnostics(self) -> dict:
        """Analyze engine diagnostic data across fleet."""
        items = self.list_unbound()
        rpms: list[float] = []
        loads: list[float] = []
        coolants: list[float] = []
        voltages: list[float] = []
        with_dtc = 0
        for item in items:
            rpm = float(item.get("avg_rpm", 0))
            load = float(item.get("avg_engine_load_pct", 0))
            coolant = float(item.get("coolant_temp_celsius", 0))
            voltage = float(item.get("battery_voltage", 0))
            dtc = item.get("diagnostic_codes", "")
            if rpm > 0:
                rpms.append(rpm)
            if load > 0:
                loads.append(load)
            if coolant > 0:
                coolants.append(coolant)
            if voltage > 0:
                voltages.append(voltage)
            if dtc:
                with_dtc += 1
        return {
            "vehicles_analyzed": len(items),
            "avg_rpm": (round(sum(rpms) / len(rpms), 0) if rpms else 0),
            "avg_engine_load_pct": (round(sum(loads) / len(loads), 1) if loads else 0.0),
            "avg_coolant_temp": (round(sum(coolants) / len(coolants), 1) if coolants else 0.0),
            "avg_battery_voltage": (round(sum(voltages) / len(voltages), 2) if voltages else 0.0),
            "vehicles_with_dtc": with_dtc,
            "dtc_rate": (round(with_dtc / len(items) * 100, 1) if items else 0.0),
        }

    def data_quality_report(self) -> dict:
        """Assess telematics data quality and coverage."""
        items = self.list_unbound()
        signal_qualities: list[float] = []
        data_points: list[int] = []
        by_source: dict[str, int] = {}
        low_quality = 0
        for item in items:
            signal = float(item.get("signal_quality_pct", 0))
            points = int(item.get("data_points_count", 0))
            source = item.get("data_source", "unknown")
            if signal > 0:
                signal_qualities.append(signal)
                if signal < 50:
                    low_quality += 1
            data_points.append(points)
            by_source[source] = by_source.get(source, 0) + 1
        avg_signal = (
            round(
                sum(signal_qualities) / len(signal_qualities),
                1,
            )
            if signal_qualities
            else 0.0
        )
        avg_points = round(sum(data_points) / len(data_points), 0) if data_points else 0
        return {
            "total_records": len(items),
            "avg_signal_quality_pct": avg_signal,
            "avg_data_points_per_record": avg_points,
            "low_quality_records": low_quality,
            "by_data_source": by_source,
        }

    def fuel_consumption_analysis(self) -> dict:
        """Analyze fuel consumption from telematics data."""
        items = self.list_unbound()
        consumption_data: list[dict] = []
        total_fuel = 0.0
        total_distance = 0.0
        for item in items:
            fuel_lph = float(item.get("fuel_consumption_lph", 0))
            distance = float(item.get("total_distance_km", 0))
            hours = float(item.get("engine_hours", 0))
            vid = item.get("vehicle_id", "")
            if fuel_lph > 0 and hours > 0:
                total_consumed = round(fuel_lph * hours, 2)
                total_fuel += total_consumed
                total_distance += distance
                km_per_liter = round(distance / total_consumed, 2) if total_consumed > 0 else 0.0
                consumption_data.append(
                    {
                        "vehicle_id": vid,
                        "fuel_consumed_liters": total_consumed,
                        "distance_km": distance,
                        "km_per_liter": km_per_liter,
                        "engine_hours": hours,
                    }
                )
        consumption_data.sort(key=lambda x: x["km_per_liter"], reverse=True)
        fleet_kpl = round(total_distance / total_fuel, 2) if total_fuel > 0 else 0.0
        return {
            "total_fuel_consumed": round(total_fuel, 2),
            "total_distance_km": round(total_distance, 1),
            "fleet_km_per_liter": fleet_kpl,
            "most_efficient": consumption_data[:5],
            "least_efficient": (consumption_data[-5:] if len(consumption_data) >= 5 else consumption_data),
        }

    def update_odometer(self, record_id: str, odometer_km: float) -> dict:
        """Update vehicle odometer reading."""
        if odometer_km < 0:
            raise ValidationError("Odometer cannot be negative")
        with self._guarded_write("update_odometer", record_id) as items:
            item = next(
                (i for i in items if i["id"] == record_id),
                None,
            )
            if not item:
                raise NotFoundError(f"Record {record_id} not found")
            item["odometer_km"] = odometer_km
            item["updated_at"] = current_timestamp()
        self._audit(
            "update_odometer",
            record_id,
            {"odometer_km": odometer_km},
        )
        return item
