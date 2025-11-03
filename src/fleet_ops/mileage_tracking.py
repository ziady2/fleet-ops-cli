"""Domain manager for mileage records."""

from .base_manager import BaseManager
from .exceptions import ValidationError
from .validators import sanitize_text


class MileageTrackingManager(BaseManager):
    """Manager for mileage records operations."""

    COLLECTION_NAME = "mileage_records"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"odometer_reading", "vehicle_id"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(str(data.get("vehicle_id", ""))) > 50:
            raise ValidationError("vehicle_id too long (max 50)")
        if len(str(data.get("trip_purpose", ""))) > 100:
            raise ValidationError("trip_purpose too long (max 100)")
        if len(str(data.get("driver_id", ""))) > 50:
            raise ValidationError("driver_id too long (max 50)")
        if len(str(data.get("route_id", ""))) > 50:
            raise ValidationError("route_id too long (max 50)")
        if len(str(data.get("notes", ""))) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        return {"vehicle_id", "notes", "trip_purpose", "driver_id", "odometer_reading", "route_id"}

    def record_reading(self, vehicle_id: str, odometer: float, trip_purpose: str = "") -> dict:
        """Record an odometer reading and calculate distance since last reading."""
        if odometer < 0:
            raise ValidationError("Odometer reading cannot be negative")
        if len(vehicle_id) > 50:
            raise ValidationError("vehicle_id too long (max 50)")
        if len(trip_purpose) > 100:
            raise ValidationError("trip_purpose too long (max 100)")
        records = self.list_unbound()
        vehicle_records = sorted(
            [r for r in records if r.get("vehicle_id") == vehicle_id],
            key=lambda r: r.get("odometer_reading", 0),
        )
        last_reading = vehicle_records[-1].get("odometer_reading", 0) if vehicle_records else 0
        if odometer < last_reading:
            raise ValidationError(f"Odometer reading {odometer} is less than last reading {last_reading}")
        distance = odometer - last_reading
        data = {
            "vehicle_id": vehicle_id,
            "odometer_reading": odometer,
            "distance_since_last": round(distance, 1),
            "trip_purpose": trip_purpose,
        }
        return self.create(data)

    def get_vehicle_mileage_summary(self, vehicle_id: str) -> dict:
        """Get mileage statistics for a vehicle."""
        if len(vehicle_id) > 50:
            raise ValidationError("vehicle_id too long (max 50)")
        records = self.list_unbound()
        vehicle_records = sorted(
            [r for r in records if r.get("vehicle_id") == vehicle_id],
            key=lambda r: r.get("created_at", ""),
        )
        if not vehicle_records:
            return {"vehicle_id": vehicle_id, "status": "no_data"}
        total_distance = sum(r.get("distance_since_last", 0) for r in vehicle_records)
        first_reading = vehicle_records[0].get("odometer_reading", 0)
        last_reading = vehicle_records[-1].get("odometer_reading", 0)
        distances = [r.get("distance_since_last", 0) for r in vehicle_records if r.get("distance_since_last", 0) > 0]
        avg_trip = sum(distances) / max(len(distances), 1) if distances else 0
        return {
            "vehicle_id": vehicle_id,
            "total_readings": len(vehicle_records),
            "first_odometer": first_reading,
            "last_odometer": last_reading,
            "total_distance": round(total_distance, 1),
            "avg_trip_distance": round(avg_trip, 1),
            "longest_trip": round(max(distances), 1) if distances else 0,
            "shortest_trip": round(min(distances), 1) if distances else 0,
        }

    def detect_anomalies(self, vehicle_id: str, threshold_multiplier: float = 3.0) -> list[dict]:
        """Detect mileage anomalies (unusually high or low readings)."""
        if threshold_multiplier <= 0:
            raise ValidationError("threshold_multiplier must be positive")
        if len(vehicle_id) > 50:
            raise ValidationError("vehicle_id too long (max 50)")
        records = self.list_unbound()
        vehicle_records = [r for r in records if r.get("vehicle_id") == vehicle_id]
        distances = [r.get("distance_since_last", 0) for r in vehicle_records if r.get("distance_since_last", 0) > 0]
        if len(distances) < 3:
            return []
        avg = sum(distances) / len(distances)
        variance = sum((d - avg) ** 2 for d in distances) / len(distances)
        std_dev = variance**0.5
        threshold = avg + std_dev * threshold_multiplier
        anomalies = []
        for r in vehicle_records:
            dist = r.get("distance_since_last", 0)
            if dist > threshold or (dist == 0 and r.get("odometer_reading", 0) > 0):
                anomalies.append(
                    {
                        "record_id": r["id"],
                        "distance": dist,
                        "avg_distance": round(avg, 1),
                        "std_dev": round(std_dev, 1),
                        "deviations": round((dist - avg) / max(std_dev, 1), 2),
                        "type": "unusually_high" if dist > threshold else "zero_distance",
                    }
                )
        return anomalies

    def project_annual_mileage(self, vehicle_id: str) -> dict:
        """Project annual mileage based on current usage patterns."""
        if len(vehicle_id) > 50:
            raise ValidationError("vehicle_id too long (max 50)")
        records = self.list_unbound()
        vehicle_records = sorted(
            [r for r in records if r.get("vehicle_id") == vehicle_id],
            key=lambda r: r.get("created_at", ""),
        )
        if len(vehicle_records) < 2:
            return {"vehicle_id": vehicle_id, "status": "insufficient_data"}
        from datetime import datetime

        first = vehicle_records[0].get("created_at", "")
        last = vehicle_records[-1].get("created_at", "")
        try:
            first_dt = datetime.fromisoformat(first.replace("Z", "+00:00"))
            last_dt = datetime.fromisoformat(last.replace("Z", "+00:00"))
        except (ValueError, AttributeError):
            return {"vehicle_id": vehicle_id, "status": "invalid_dates"}
        days_span = max((last_dt - first_dt).days, 1)
        total_distance = sum(r.get("distance_since_last", 0) for r in vehicle_records)
        daily_rate = total_distance / days_span
        annual_projection = daily_rate * 365
        return {
            "vehicle_id": vehicle_id,
            "days_tracked": days_span,
            "total_distance": round(total_distance, 1),
            "daily_rate": round(daily_rate, 2),
            "weekly_rate": round(daily_rate * 7, 1),
            "monthly_rate": round(daily_rate * 30.44, 1),
            "annual_projection": round(annual_projection, 0),
        }
