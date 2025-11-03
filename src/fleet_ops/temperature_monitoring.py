"""Fleet operations temperature monitoring module."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .validators import sanitize_text


class TemperatureMonitoringManager(BaseManager):
    """Manager for temperature_readings operations."""

    COLLECTION_NAME = "temperature_readings"

    def _validate_data(self, data: dict) -> None:
        """Validate required fields and string lengths."""
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"reading_time", "sensor_id", "temperature_celsius", "vehicle_id"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("sensor_id", "")) > 100:
            raise ValidationError("sensor_id too long (max 100)")
        if len(data.get("compartment", "")) > 100:
            raise ValidationError("compartment too long (max 100)")
        if len(data.get("cargo_type", "")) > 200:
            raise ValidationError("cargo_type too long (max 200)")

    def _allowed_fields(self) -> set[str]:
        """Fields allowed in update operations."""
        return {
            "alert_triggered",
            "cargo_type",
            "compartment",
            "humidity_percent",
            "max_threshold",
            "min_threshold",
            "notes",
            "reading_time",
            "sensor_id",
            "tags",
            "temperature_celsius",
            "vehicle_id",
        }

    def check_compliance(self, vehicle_id: str) -> dict:
        """Check if all readings for a vehicle are within cold chain thresholds."""
        if len(vehicle_id) > 100:
            raise ValidationError("vehicle_id too long (max 100)")
        items = self.list_unbound()
        readings = [r for r in items if r.get("vehicle_id") == vehicle_id]
        violations: list[dict] = []
        for r in readings:
            temp = float(r.get("temperature_celsius", 0))
            min_t = float(r.get("min_threshold", -999))
            max_t = float(r.get("max_threshold", 999))
            if temp < min_t or temp > max_t:
                violations.append(
                    {
                        "reading_id": r["id"],
                        "temperature": temp,
                        "min_threshold": min_t,
                        "max_threshold": max_t,
                        "deviation": temp - max_t if temp > max_t else min_t - temp,
                        "time": r.get("reading_time", ""),
                    }
                )
        return {
            "vehicle_id": vehicle_id,
            "total_readings": len(readings),
            "violations": len(violations),
            "compliant": len(violations) == 0,
            "violation_details": violations,
        }

    def get_temperature_trend(self, vehicle_id: str, hours: int = 24) -> dict:
        """Analyze temperature trend for a vehicle over a time window."""
        if len(vehicle_id) > 100:
            raise ValidationError("vehicle_id too long (max 100)")
        import datetime

        items = self.list_unbound()
        cutoff = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=hours)
        readings = []
        for r in items:
            if r.get("vehicle_id") != vehicle_id:
                continue
            try:
                rt = datetime.datetime.fromisoformat(r.get("reading_time", "").replace("Z", "+00:00"))
                if rt >= cutoff:
                    readings.append(r)
            except (ValueError, TypeError):
                pass
        if not readings:
            return {"vehicle_id": vehicle_id, "readings": 0, "trend": "insufficient_data"}
        temps = [float(r.get("temperature_celsius", 0)) for r in readings]
        avg_temp = sum(temps) / len(temps)
        min_temp = min(temps)
        max_temp = max(temps)
        variance = max_temp - min_temp
        half = len(temps) // 2
        first_half_avg = sum(temps[: max(1, half)]) / max(1, half)
        second_half_avg = sum(temps[max(1, half) :]) / max(1, len(temps) - half)
        if second_half_avg > first_half_avg + 1:
            trend = "rising"
        elif second_half_avg < first_half_avg - 1:
            trend = "falling"
        else:
            trend = "stable"
        return {
            "vehicle_id": vehicle_id,
            "readings": len(readings),
            "avg_celsius": round(avg_temp, 2),
            "min_celsius": round(min_temp, 2),
            "max_celsius": round(max_temp, 2),
            "variance": round(variance, 2),
            "trend": trend,
        }

    def trigger_alert(self, reading_id: str, alert_type: str) -> dict:
        """Trigger a temperature alert for a specific reading."""
        valid_types = ("high_temp", "low_temp", "sensor_failure", "rapid_change", "threshold_breach")
        if alert_type not in valid_types:
            raise ValidationError(f"Invalid alert_type: {alert_type}. Valid: {valid_types}")
        from .utils import current_timestamp

        with self._guarded_write("trigger_alert", reading_id) as items:
            reading = next((r for r in items if r["id"] == reading_id), None)
            if not reading:
                raise NotFoundError(f"Reading {reading_id} not found")
            reading["alert_triggered"] = True
            reading["alert_type"] = alert_type
            reading["alert_time"] = current_timestamp()
            reading["updated_at"] = current_timestamp()
        self._audit("trigger_alert", reading_id, {"alert_type": alert_type})
        return reading

    def calibrate_sensor(self, sensor_id: str, offset_celsius: float) -> dict:
        """Apply calibration offset to all readings from a sensor."""
        if abs(offset_celsius) > 10:
            raise ValidationError("Calibration offset too large (max +/-10)")
        if len(sensor_id) > 100:
            raise ValidationError("sensor_id too long (max 100)")
        from .utils import current_timestamp

        calibrated_count = 0
        with self._guarded_write("calibrate_sensor", sensor_id) as items:
            for reading in items:
                if reading.get("sensor_id") == sensor_id:
                    original = float(reading.get("temperature_celsius", 0))
                    reading["temperature_celsius"] = round(original + offset_celsius, 2)
                    reading["calibration_offset"] = offset_celsius
                    reading["calibrated_at"] = current_timestamp()
                    calibrated_count += 1
        self._audit(
            "calibrate_sensor",
            sensor_id,
            {
                "offset": offset_celsius,
                "readings_calibrated": calibrated_count,
            },
        )
        return {"sensor_id": sensor_id, "offset": offset_celsius, "calibrated": calibrated_count}

    def get_haccp_log(self, vehicle_id: str, start_date: str, end_date: str) -> dict:
        """Generate HACCP-compliant temperature log for auditing."""
        if len(vehicle_id) > 100:
            raise ValidationError("vehicle_id too long (max 100)")
        import datetime

        try:
            start_dt = datetime.datetime.fromisoformat(start_date.replace("Z", "+00:00"))
            end_dt = datetime.datetime.fromisoformat(end_date.replace("Z", "+00:00"))
        except (ValueError, TypeError) as exc:
            raise ValidationError(f"Invalid date format: {exc}") from exc
        items = self.list_unbound()
        entries: list[dict] = []
        violations_count = 0
        for r in items:
            if r.get("vehicle_id") != vehicle_id:
                continue
            try:
                rt = datetime.datetime.fromisoformat(r.get("reading_time", "").replace("Z", "+00:00"))
                if start_dt <= rt <= end_dt:
                    temp = float(r.get("temperature_celsius", 0))
                    min_t = float(r.get("min_threshold", -999))
                    max_t = float(r.get("max_threshold", 999))
                    compliant = min_t <= temp <= max_t
                    if not compliant:
                        violations_count += 1
                    entries.append(
                        {
                            "time": r.get("reading_time"),
                            "sensor": r.get("sensor_id"),
                            "temperature": temp,
                            "compliant": compliant,
                            "compartment": r.get("compartment", ""),
                        }
                    )
            except (ValueError, TypeError):
                pass
        return {
            "vehicle_id": vehicle_id,
            "period": {"start": start_date, "end": end_date},
            "total_readings": len(entries),
            "violations": violations_count,
            "compliance_rate": round((len(entries) - violations_count) / max(1, len(entries)) * 100, 1),
            "entries": sorted(entries, key=lambda x: x.get("time", "")),
        }
