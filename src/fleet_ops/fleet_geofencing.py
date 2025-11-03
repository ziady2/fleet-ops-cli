"""Fleet geofencing and zone management."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetGeofencingManager(BaseManager):
    """Fleet geofencing zone management and alerts."""

    COLLECTION_NAME = "fleet_geofencing"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"zone_name", "zone_type", "center_lat"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("zone_name", "")) > 200:
            raise ValidationError("zone_name too long (max 200)")
        if len(data.get("zone_type", "")) > 50:
            raise ValidationError("zone_type too long (max 50)")
        lat = data.get("center_lat", 0)
        if not isinstance(lat, (int, float)) or lat < -90 or lat > 90:
            raise ValidationError("center_lat must be between -90 and 90")

    def _allowed_fields(self) -> set:
        return {
            "alert_count",
            "alert_on_enter",
            "alert_on_exit",
            "center_lat",
            "center_lon",
            "dwell_time_limit_min",
            "notes",
            "radius_m",
            "speed_limit_kmh",
            "tags",
            "total_entries",
            "total_exits",
            "vehicles_inside",
            "zone_name",
            "zone_type",
        }

    def zone_overview(self) -> dict:
        """Overview of geofencing zones."""
        items = self.list_unbound()
        by_type: dict[str, int] = {}
        total_alerts = 0
        total_entries = 0
        total_exits = 0
        for item in items:
            ztype = item.get("zone_type", "general")
            alerts = int(item.get("alert_count", 0))
            entries = int(item.get("total_entries", 0))
            exits = int(item.get("total_exits", 0))
            by_type[ztype] = by_type.get(ztype, 0) + 1
            total_alerts += alerts
            total_entries += entries
            total_exits += exits
        return {
            "total_zones": len(items),
            "total_alerts": total_alerts,
            "total_entries": total_entries,
            "total_exits": total_exits,
            "by_zone_type": by_type,
        }

    def alert_analysis(self) -> dict:
        """Analyze geofence alerts."""
        items = self.list_unbound()
        alert_zones: list[dict] = []
        for item in items:
            alerts = int(item.get("alert_count", 0))
            if alerts > 0:
                alert_zones.append(
                    {
                        "zone_name": item.get("zone_name", ""),
                        "zone_type": item.get("zone_type", ""),
                        "alerts": alerts,
                        "enter_alerts": item.get("alert_on_enter", False),
                        "exit_alerts": item.get("alert_on_exit", False),
                    }
                )
        alert_zones.sort(key=lambda x: x["alerts"], reverse=True)
        return {
            "zones_with_alerts": len(alert_zones),
            "most_alerts": alert_zones[:10],
        }

    def dwell_analysis(self) -> dict:
        """Analyze dwell time violations."""
        items = self.list_unbound()
        dwell_zones: list[dict] = []
        for item in items:
            limit = int(item.get("dwell_time_limit_min", 0))
            inside = int(item.get("vehicles_inside", 0))
            if limit > 0 and inside > 0:
                dwell_zones.append(
                    {
                        "zone_name": item.get("zone_name", ""),
                        "dwell_limit_min": limit,
                        "vehicles_inside": inside,
                    }
                )
        dwell_zones.sort(key=lambda x: x["vehicles_inside"], reverse=True)
        return {"dwell_monitoring": dwell_zones}

    def speed_zone_report(self) -> dict:
        """Report on speed-limited zones."""
        items = self.list_unbound()
        speed_zones: list[dict] = []
        for item in items:
            limit = float(item.get("speed_limit_kmh", 0))
            if limit > 0:
                speed_zones.append(
                    {
                        "zone_name": item.get("zone_name", ""),
                        "speed_limit_kmh": limit,
                        "radius_m": float(item.get("radius_m", 0)),
                    }
                )
        speed_zones.sort(key=lambda x: x["speed_limit_kmh"])
        return {"speed_zones": speed_zones}

    def register_entry(self, zone_id: str, vehicle_id: str) -> dict:
        """Register a vehicle entering a geofence zone."""
        if len(vehicle_id) > 100:
            raise ValidationError("vehicle_id too long (max 100)")
        with self._guarded_write("register_entry", zone_id) as items:
            item = next((i for i in items if i["id"] == zone_id), None)
            if not item:
                raise NotFoundError(f"Zone {zone_id} not found")
            entries = int(item.get("total_entries", 0))
            inside = int(item.get("vehicles_inside", 0))
            item["total_entries"] = entries + 1
            item["vehicles_inside"] = inside + 1
            if item.get("alert_on_enter", False):
                alerts = int(item.get("alert_count", 0))
                item["alert_count"] = alerts + 1
            item["updated_at"] = current_timestamp()
        self._audit("register_entry", zone_id, {"vehicle_id": vehicle_id})
        return item
