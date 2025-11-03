"""Cargo temperature monitoring and cold chain management."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class CargoTemperatureManager(BaseManager):
    """Cargo temperature monitoring and cold chain management."""

    COLLECTION_NAME = "cargo_temperature"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"shipment_id", "cargo_type", "sensor_id"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("shipment_id", "")) > 100:
            raise ValidationError("shipment_id too long (max 100)")
        if len(data.get("cargo_type", "")) > 100:
            raise ValidationError("cargo_type too long (max 100)")
        if len(data.get("sensor_id", "")) > 100:
            raise ValidationError("sensor_id too long (max 100)")
        if len(data.get("location", "")) > 200:
            raise ValidationError("location too long (max 200)")

    def _allowed_fields(self) -> set:
        return {
            "alert_triggered",
            "ambient_temp_celsius",
            "cargo_type",
            "compartment",
            "current_temp_celsius",
            "door_open_duration_minutes",
            "humidity_pct",
            "location",
            "max_temp_celsius",
            "min_temp_celsius",
            "notes",
            "reading_timestamp",
            "sensor_id",
            "shipment_id",
            "tags",
            "target_temp_celsius",
            "temp_variance",
            "vehicle_id",
        }

    def cold_chain_compliance(self) -> dict:
        """Analyze cold chain compliance across shipments."""
        items = self.list_unbound()
        compliant = 0
        non_compliant = 0
        excursions: list[dict] = []
        for item in items:
            current = float(item.get("current_temp_celsius", 0))
            min_t = float(item.get("min_temp_celsius", -999))
            max_t = float(item.get("max_temp_celsius", 999))
            target = float(item.get("target_temp_celsius", 0))
            if min_t <= current <= max_t:
                compliant += 1
            else:
                non_compliant += 1
                deviation = 0.0
                if current > max_t:
                    deviation = round(current - max_t, 2)
                elif current < min_t:
                    deviation = round(min_t - current, 2)
                excursions.append(
                    {
                        "shipment_id": item.get("shipment_id", ""),
                        "cargo_type": item.get("cargo_type", ""),
                        "current_temp": current,
                        "target_temp": target,
                        "deviation": deviation,
                        "sensor_id": item.get("sensor_id", ""),
                    }
                )
        total = len(items)
        excursions.sort(key=lambda x: x["deviation"], reverse=True)
        return {
            "total_readings": total,
            "compliant": compliant,
            "non_compliant": non_compliant,
            "compliance_rate": (round(compliant / total * 100, 1) if total > 0 else 0.0),
            "excursions": excursions[:10],
        }

    def temperature_stability(self) -> dict:
        """Analyze temperature stability by cargo type."""
        items = self.list_unbound()
        by_cargo: dict[str, dict] = {}
        for item in items:
            ctype = item.get("cargo_type", "unknown")
            current = float(item.get("current_temp_celsius", 0))
            target = float(item.get("target_temp_celsius", 0))
            variance = float(item.get("temp_variance", 0))
            if ctype not in by_cargo:
                by_cargo[ctype] = {
                    "readings": 0,
                    "total_variance": 0.0,
                    "max_variance": 0.0,
                    "deviations": [],
                }
            by_cargo[ctype]["readings"] += 1
            by_cargo[ctype]["total_variance"] += variance
            if variance > by_cargo[ctype]["max_variance"]:
                by_cargo[ctype]["max_variance"] = variance
            if target > 0:
                dev = abs(current - target)
                by_cargo[ctype]["deviations"].append(dev)
        result: list[dict] = []
        for ctype, data in by_cargo.items():
            count = data["readings"]
            avg_variance = round(data["total_variance"] / count, 2) if count > 0 else 0.0
            devs = data["deviations"]
            avg_dev = round(sum(devs) / len(devs), 2) if devs else 0.0
            stability_score = max(0, round(100 - avg_variance * 10 - avg_dev * 5, 1))
            result.append(
                {
                    "cargo_type": ctype,
                    "readings": count,
                    "avg_variance": avg_variance,
                    "max_variance": round(data["max_variance"], 2),
                    "avg_deviation_from_target": avg_dev,
                    "stability_score": stability_score,
                }
            )
        result.sort(
            key=lambda x: x["stability_score"],
            reverse=True,
        )
        return {"cargo_types": result}

    def humidity_analysis(self) -> dict:
        """Analyze humidity levels across monitored cargo."""
        items = self.list_unbound()
        humidity_readings: list[float] = []
        high_humidity: list[dict] = []
        low_humidity: list[dict] = []
        for item in items:
            humidity = float(item.get("humidity_pct", 0))
            if humidity > 0:
                humidity_readings.append(humidity)
                if humidity > 80:
                    high_humidity.append(
                        {
                            "shipment_id": item.get("shipment_id", ""),
                            "humidity_pct": humidity,
                            "cargo_type": item.get("cargo_type", ""),
                        }
                    )
                elif humidity < 30:
                    low_humidity.append(
                        {
                            "shipment_id": item.get("shipment_id", ""),
                            "humidity_pct": humidity,
                            "cargo_type": item.get("cargo_type", ""),
                        }
                    )
        avg_humidity = (
            round(
                sum(humidity_readings) / len(humidity_readings),
                1,
            )
            if humidity_readings
            else 0.0
        )
        return {
            "total_readings": len(humidity_readings),
            "avg_humidity_pct": avg_humidity,
            "min_humidity": (round(min(humidity_readings), 1) if humidity_readings else 0.0),
            "max_humidity": (round(max(humidity_readings), 1) if humidity_readings else 0.0),
            "high_humidity_alerts": high_humidity[:5],
            "low_humidity_alerts": low_humidity[:5],
        }

    def door_open_impact(self) -> dict:
        """Analyze impact of door openings on temperature."""
        items = self.list_unbound()
        with_door_open: list[dict] = []
        total_door_time = 0.0
        temp_spikes_count = 0
        for item in items:
            door_min = float(item.get("door_open_duration_minutes", 0))
            if door_min > 0:
                total_door_time += door_min
                current = float(item.get("current_temp_celsius", 0))
                target = float(item.get("target_temp_celsius", 0))
                deviation = abs(current - target)
                if deviation > 2:
                    temp_spikes_count += 1
                with_door_open.append(
                    {
                        "shipment_id": item.get("shipment_id", ""),
                        "door_open_minutes": door_min,
                        "temp_deviation": round(deviation, 2),
                        "current_temp": current,
                    }
                )
        with_door_open.sort(
            key=lambda x: x["door_open_minutes"],
            reverse=True,
        )
        return {
            "total_door_events": len(with_door_open),
            "total_door_open_minutes": round(total_door_time, 1),
            "avg_door_open_minutes": (
                round(
                    total_door_time / len(with_door_open),
                    1,
                )
                if with_door_open
                else 0.0
            ),
            "temp_spike_events": temp_spikes_count,
            "longest_openings": with_door_open[:5],
        }

    def trigger_alert(self, record_id: str, reason: str) -> dict:
        """Trigger a temperature alert for a reading."""
        if not reason or len(reason) > 500:
            raise ValidationError("Alert reason required (max 500 chars)")
        with self._guarded_write("trigger_alert", record_id) as items:
            item = next(
                (i for i in items if i["id"] == record_id),
                None,
            )
            if not item:
                raise NotFoundError(f"Temperature record {record_id} not found")
            item["alert_triggered"] = True
            item["notes"] = reason
            item["updated_at"] = current_timestamp()
        self._audit(
            "trigger_alert",
            record_id,
            {"reason": reason},
        )
        return item
