"""Manager for gps records operations."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .validators import sanitize_text


class GpsTrackingManager(BaseManager):
    """Manage gps records."""

    COLLECTION_NAME = "gps_records"

    def _validate_data(self, data: dict) -> None:
        """Validate input data before creation."""
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"latitude", "longitude", "timestamp", "vehicle_id"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("event_type", "")) > 50:
            raise ValidationError("event_type too long (max 50)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")
        if len(data.get("geofence_id", "")) > 100:
            raise ValidationError("geofence_id too long (max 100)")

    def _allowed_fields(self) -> set[str]:
        """Return fields allowed in update()."""
        return {
            "accuracy",
            "altitude",
            "event_type",
            "geofence_id",
            "heading",
            "latitude",
            "longitude",
            "notes",
            "speed_kmh",
            "tags",
            "timestamp",
            "vehicle_id",
        }

    def get_by_vehicle(self, vehicle_id: str) -> list[dict]:
        """Get records by vehicle_id."""
        items = self.list_unbound()
        return [i for i in items if i.get("vehicle_id") == vehicle_id]

    def get_latest_position(self, vehicle_id: str) -> dict | None:
        """Get the latest GPS position for a vehicle."""
        items = self.list_unbound()
        vehicle_records = [r for r in items if r.get("vehicle_id") == vehicle_id]
        if not vehicle_records:
            return None
        return max(vehicle_records, key=lambda r: r.get("timestamp", ""))

    def get_in_geofence(self, geofence_id: str) -> list[dict]:
        """Get GPS records within a geofence."""
        items = self.list_unbound()
        return [r for r in items if r.get("geofence_id") == geofence_id]

    def update_position(self, record_id: str, latitude: float, longitude: float) -> dict:
        """Update the position of a GPS record."""
        from .utils import current_timestamp

        with self._guarded_write("update_position", record_id) as items:
            record = next((r for r in items if r["id"] == record_id), None)
            if not record:
                raise NotFoundError(f"GPS record {record_id} not found")
            record["latitude"] = latitude
            record["longitude"] = longitude
            record["updated_at"] = current_timestamp()
        self._audit("update_position", record_id, {"latitude": latitude, "longitude": longitude})
        return record

    def assign_geofence(self, record_id: str, geofence_id: str) -> dict:
        """Assign a geofence to a GPS record."""
        from .utils import current_timestamp

        if len(geofence_id) > 100:
            raise ValidationError("geofence_id too long (max 100)")
        with self._guarded_write("assign_geofence", record_id) as items:
            record = next((r for r in items if r["id"] == record_id), None)
            if not record:
                raise NotFoundError(f"GPS record {record_id} not found")
            record["geofence_id"] = geofence_id
            record["updated_at"] = current_timestamp()
        self._audit("assign_geofence", record_id, {"geofence_id": geofence_id})
        return record

    def archive_record(self, record_id: str, reason: str = "") -> dict:
        """Archive a record by marking it as archived."""
        if len(reason) > 500:
            raise ValidationError("reason too long (max 500)")
        from .utils import current_timestamp

        with self._guarded_write("archive", record_id) as items:
            record = next((r for r in items if r["id"] == record_id), None)
            if not record:
                raise NotFoundError(f"Record {record_id} not found")
            record["archived"] = True
            record["archived_at"] = current_timestamp()
            record["archive_reason"] = reason
            record["updated_at"] = current_timestamp()
        self._audit("archive", record_id, {"reason": reason})
        return record

    def restore_record(self, record_id: str) -> dict:
        """Restore a previously archived record."""
        from .utils import current_timestamp

        with self._guarded_write("restore", record_id) as items:
            record = next((r for r in items if r["id"] == record_id), None)
            if not record:
                raise NotFoundError(f"Record {record_id} not found")
            if not record.get("archived"):
                raise ValidationError(f"Record {record_id} is not archived")
            record["archived"] = False
            record.pop("archived_at", None)
            record.pop("archive_reason", None)
            record["updated_at"] = current_timestamp()
        self._audit("restore", record_id, {})
        return record

    def get_active_records(self) -> list[dict]:
        """Get all non-archived records."""
        items = self.list_unbound()
        return [r for r in items if not r.get("archived", False)]

    def get_archived_records(self) -> list[dict]:
        """Get all archived records."""
        items = self.list_unbound()
        return [r for r in items if r.get("archived", False)]

    def get_summary(self) -> dict:
        """Get summary statistics for all records."""
        items = self.list_unbound()
        active = [r for r in items if not r.get("archived", False)]
        archived = [r for r in items if r.get("archived", False)]
        all_tags: dict[str, int] = {}
        for item in items:
            for tag in item.get("tags", []):
                all_tags[tag] = all_tags.get(tag, 0) + 1
        return {
            "total_records": len(items),
            "active_records": len(active),
            "archived_records": len(archived),
            "top_tags": dict(sorted(all_tags.items(), key=lambda x: x[1], reverse=True)[:10]),
        }

    def bulk_archive(self, record_ids: list[str], reason: str = "") -> dict:
        """Archive multiple records at once."""
        if len(reason) > 500:
            raise ValidationError("reason too long (max 500)")
        archived: list[str] = []
        errors: list[dict] = []
        for rid in record_ids:
            try:
                self.archive_record(rid, reason)
                archived.append(rid)
            except (NotFoundError, ValidationError) as exc:
                errors.append({"id": rid, "error": str(exc)})
        return {"archived": archived, "errors": errors}

    def get_by_priority(self, priority: str) -> list[dict]:
        """Get records filtered by priority level."""
        items = self.list_unbound()
        return [r for r in items if r.get("priority") == priority]

    def get_high_priority(self) -> list[dict]:
        """Get records with high or critical priority."""
        items = self.list_unbound()
        return [r for r in items if r.get("priority") in ("high", "critical")]

    def count_by_field(self, field: str) -> dict[str, int]:
        """Count records grouped by a field value."""
        items = self.list_unbound()
        counts: dict[str, int] = {}
        for item in items:
            val = str(item.get(field, "unknown"))
            counts[val] = counts.get(val, 0) + 1
        return counts

    def get_recent(self, limit: int = 20) -> list[dict]:
        """Get the most recently created records."""
        items = self.list_unbound()
        sorted_items = sorted(items, key=lambda x: x.get("created_at", ""), reverse=True)
        return sorted_items[:limit]

    def get_modified_since(self, since_date: str) -> list[dict]:
        """Get records modified after the given date."""
        items = self.list_unbound()
        return [r for r in items if r.get("updated_at", "") >= since_date]

    def geofence_check(self, position_id: str, boundaries: dict) -> dict:
        """Check if a GPS position is within a rectangular geofence."""
        positions = self.list_unbound()
        position = next((p for p in positions if p["id"] == position_id), None)
        if not position:
            raise NotFoundError(f"Position {position_id} not found")
        lat = position.get("latitude", 0)
        lon = position.get("longitude", 0)
        min_lat = boundaries.get("min_lat", -90)
        max_lat = boundaries.get("max_lat", 90)
        min_lon = boundaries.get("min_lon", -180)
        max_lon = boundaries.get("max_lon", 180)
        inside = min_lat <= lat <= max_lat and min_lon <= lon <= max_lon
        return {
            "position_id": position_id,
            "latitude": lat,
            "longitude": lon,
            "inside_geofence": inside,
            "distance_to_nearest_boundary": round(
                min(
                    abs(lat - min_lat),
                    abs(lat - max_lat),
                    abs(lon - min_lon),
                    abs(lon - max_lon),
                ),
                4,
            ),
        }

    def detect_speed_violation(self, vehicle_id: str, speed_limit: float = 65.0) -> list[dict]:
        """Find GPS records where vehicle exceeded speed limit."""
        if speed_limit <= 0:
            raise ValidationError("Speed limit must be positive")
        records = self.list_unbound()
        vehicle_records = [r for r in records if r.get("vehicle_id") == vehicle_id]
        violations = []
        for r in vehicle_records:
            speed = r.get("speed", 0)
            if speed > speed_limit:
                excess = speed - speed_limit
                violations.append(
                    {
                        "record_id": r["id"],
                        "speed": round(speed, 1),
                        "limit": speed_limit,
                        "excess_mph": round(excess, 1),
                        "severity": "critical" if excess > 25 else "major" if excess > 15 else "minor",
                    }
                )
        return violations

    def calculate_idle_time(self, vehicle_id: str, speed_threshold: float = 2.0) -> dict:
        """Calculate total idle time (speed below threshold) for a vehicle."""
        if speed_threshold < 0:
            raise ValidationError("Speed threshold cannot be negative")
        records = self.list_unbound()
        vehicle_records = [r for r in records if r.get("vehicle_id") == vehicle_id]
        idle_count = sum(
            1 for r in vehicle_records if r.get("speed", 0) <= speed_threshold and r.get("engine_on", True)
        )
        total = len(vehicle_records)
        idle_pct = (idle_count / max(total, 1)) * 100
        avg_idle_duration = sum(
            r.get("duration_min", 1) for r in vehicle_records if r.get("speed", 0) <= speed_threshold
        )
        return {
            "vehicle_id": vehicle_id,
            "total_records": total,
            "idle_records": idle_count,
            "idle_pct": round(idle_pct, 1),
            "total_idle_minutes": round(avg_idle_duration, 1),
            "fuel_wasted_gallons": round(avg_idle_duration * 0.8 / 60, 2),
        }

    def calculate_trip_distance(self, vehicle_id: str) -> dict:
        """Calculate total distance traveled using GPS coordinates with haversine formula."""
        import math

        records = self.list_unbound()
        vehicle_records = sorted(
            [r for r in records if r.get("vehicle_id") == vehicle_id],
            key=lambda x: x.get("timestamp", x.get("created_at", "")),
        )
        if len(vehicle_records) < 2:
            return {"vehicle_id": vehicle_id, "total_km": 0, "segments": 0}
        total_km = 0.0
        for i in range(len(vehicle_records) - 1):
            lat1 = math.radians(vehicle_records[i].get("latitude", 0))
            lon1 = math.radians(vehicle_records[i].get("longitude", 0))
            lat2 = math.radians(vehicle_records[i + 1].get("latitude", 0))
            lon2 = math.radians(vehicle_records[i + 1].get("longitude", 0))
            dlat = lat2 - lat1
            dlon = lon2 - lon1
            a = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
            c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
            total_km += 6371.0 * c
        return {
            "vehicle_id": vehicle_id,
            "total_km": round(total_km, 2),
            "total_miles": round(total_km * 0.621371, 2),
            "segments": len(vehicle_records) - 1,
            "avg_segment_km": round(total_km / max(len(vehicle_records) - 1, 1), 2),
        }
