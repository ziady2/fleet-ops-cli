"""Fleet operations geofence management module."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .validators import sanitize_text


class GeofenceManager(BaseManager):
    """Manager for geofences operations."""

    COLLECTION_NAME = "geofences"

    def _validate_data(self, data: dict) -> None:
        """Validate required fields and string lengths."""
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"latitude", "longitude", "name", "radius_meters"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("name", "")) > 200:
            raise ValidationError("name too long (max 200)")
        if len(data.get("fence_type", "")) > 50:
            raise ValidationError("fence_type too long (max 50)")
        if len(data.get("notes", "")) > 1000:
            raise ValidationError("notes too long (max 1000)")

    def _allowed_fields(self) -> set[str]:
        """Fields allowed in update operations."""
        return {
            "active",
            "alert_on_enter",
            "alert_on_exit",
            "dwell_time_limit_minutes",
            "fence_type",
            "latitude",
            "longitude",
            "name",
            "notes",
            "radius_meters",
            "speed_limit_kmh",
            "tags",
        }

    def check_position(self, latitude: float, longitude: float) -> list[dict]:
        """Check which geofences a given GPS position falls within."""
        import math

        items = self.list_unbound()
        matches = []
        for fence in items:
            if not fence.get("active", True):
                continue
            flat = float(fence.get("latitude", 0))
            flon = float(fence.get("longitude", 0))
            radius = float(fence.get("radius_meters", 0))
            dlat = math.radians(latitude - flat)
            dlon = math.radians(longitude - flon)
            a = (
                math.sin(dlat / 2) ** 2
                + math.cos(math.radians(flat)) * math.cos(math.radians(latitude)) * math.sin(dlon / 2) ** 2
            )
            c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
            distance = 6371000 * c
            if distance <= radius:
                matches.append(
                    {
                        "fence_id": fence["id"],
                        "name": fence.get("name"),
                        "distance_meters": round(distance, 1),
                        "speed_limit": fence.get("speed_limit_kmh"),
                        "alert_on_enter": fence.get("alert_on_enter", False),
                        "alert_on_exit": fence.get("alert_on_exit", False),
                    }
                )
        return matches

    def record_crossing(self, fence_id: str, vehicle_id: str, direction: str) -> dict:
        """Record a vehicle entering or exiting a geofence."""
        if direction not in ("enter", "exit"):
            raise ValidationError("direction must be 'enter' or 'exit'")
        if len(vehicle_id) > 100:
            raise ValidationError("vehicle_id too long (max 100)")
        from .utils import current_timestamp

        with self._guarded_write("record_crossing", fence_id) as items:
            fence = next((f for f in items if f["id"] == fence_id), None)
            if not fence:
                raise NotFoundError(f"Geofence {fence_id} not found")
            crossings = fence.get("crossing_log", [])
            crossings.append(
                {
                    "vehicle_id": vehicle_id,
                    "direction": direction,
                    "timestamp": current_timestamp(),
                }
            )
            fence["crossing_log"] = crossings[-200:]
            if direction == "enter":
                vehicles_inside = set(fence.get("vehicles_inside", []))
                vehicles_inside.add(vehicle_id)
                fence["vehicles_inside"] = list(vehicles_inside)
            else:
                vehicles_inside = set(fence.get("vehicles_inside", []))
                vehicles_inside.discard(vehicle_id)
                fence["vehicles_inside"] = list(vehicles_inside)
            fence["updated_at"] = current_timestamp()
        self._audit(
            "record_crossing",
            fence_id,
            {
                "vehicle_id": vehicle_id,
                "direction": direction,
            },
        )
        return fence

    def check_dwell_time(self, fence_id: str) -> list[dict]:
        """Find vehicles that have exceeded the dwell time limit."""
        fence = self.get(fence_id)
        if not fence:
            raise NotFoundError(f"Geofence {fence_id} not found")
        limit_minutes = int(fence.get("dwell_time_limit_minutes", 0))
        if limit_minutes <= 0:
            return []
        import datetime

        vehicles_inside = fence.get("vehicles_inside", [])
        crossings = fence.get("crossing_log", [])
        now = datetime.datetime.now(datetime.timezone.utc)
        exceeding = []
        for vid in vehicles_inside:
            enter_time = None
            for crossing in reversed(crossings):
                if crossing.get("vehicle_id") == vid and crossing.get("direction") == "enter":
                    try:
                        enter_time = datetime.datetime.fromisoformat(crossing["timestamp"].replace("Z", "+00:00"))
                    except (ValueError, TypeError):
                        pass
                    break
            if enter_time:
                dwell = (now - enter_time).total_seconds() / 60
                if dwell > limit_minutes:
                    exceeding.append(
                        {
                            "vehicle_id": vid,
                            "dwell_minutes": round(dwell, 1),
                            "limit_minutes": limit_minutes,
                            "excess_minutes": round(dwell - limit_minutes, 1),
                        }
                    )
        return exceeding

    def check_speed_violation(self, fence_id: str, vehicle_id: str, speed_kmh: float) -> dict:
        """Check if a vehicle speed exceeds the geofence speed limit."""
        if len(vehicle_id) > 100:
            raise ValidationError("vehicle_id too long (max 100)")
        fence = self.get(fence_id)
        if not fence:
            raise NotFoundError(f"Geofence {fence_id} not found")
        limit = float(fence.get("speed_limit_kmh", 0))
        if limit <= 0:
            return {"fence_id": fence_id, "vehicle_id": vehicle_id, "violation": False}
        violation = speed_kmh > limit
        return {
            "fence_id": fence_id,
            "vehicle_id": vehicle_id,
            "speed_kmh": speed_kmh,
            "speed_limit_kmh": limit,
            "violation": violation,
            "excess_kmh": round(speed_kmh - limit, 1) if violation else 0,
        }

    def get_zone_activity(self, fence_id: str, hours: int = 24) -> dict:
        """Get activity summary for a geofence zone."""
        fence = self.get(fence_id)
        if not fence:
            raise NotFoundError(f"Geofence {fence_id} not found")
        import datetime

        cutoff = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=hours)
        crossings = fence.get("crossing_log", [])
        enters = 0
        exits = 0
        unique_vehicles: set[str] = set()
        for c in crossings:
            try:
                ts = datetime.datetime.fromisoformat(c.get("timestamp", "").replace("Z", "+00:00"))
                if ts >= cutoff:
                    if c.get("direction") == "enter":
                        enters += 1
                    else:
                        exits += 1
                    unique_vehicles.add(c.get("vehicle_id", ""))
            except (ValueError, TypeError):
                pass
        return {
            "fence_id": fence_id,
            "name": fence.get("name"),
            "hours": hours,
            "entries": enters,
            "exits": exits,
            "unique_vehicles": len(unique_vehicles),
            "currently_inside": len(fence.get("vehicles_inside", [])),
        }
