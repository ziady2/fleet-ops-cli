"""Fleet asset and equipment tracking."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetAssetTrackingManager(BaseManager):
    """Fleet asset and equipment GPS tracking."""

    COLLECTION_NAME = "fleet_asset_tracking"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"asset_id", "asset_type", "tracking_device_id"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("asset_id", "")) > 100:
            raise ValidationError("asset_id too long (max 100)")
        if len(data.get("asset_type", "")) > 100:
            raise ValidationError("asset_type too long (max 100)")
        if len(data.get("tracking_device_id", "")) > 100:
            raise ValidationError("tracking_device_id too long (max 100)")
        if len(data.get("assigned_location", "")) > 300:
            raise ValidationError("assigned_location too long (max 300)")

    def _allowed_fields(self) -> set:
        return {
            "asset_id",
            "asset_type",
            "assigned_driver",
            "assigned_location",
            "battery_level_pct",
            "condition",
            "current_latitude",
            "current_longitude",
            "device_firmware",
            "geofence_id",
            "last_maintenance_date",
            "last_ping_time",
            "motion_detected",
            "notes",
            "purchase_cost",
            "signal_strength_pct",
            "speed_kmh",
            "tags",
            "tracking_device_id",
            "utilization_hours",
        }

    def asset_location_map(self) -> dict:
        """Generate asset location overview."""
        items = self.list_unbound()
        by_type: dict[str, int] = {}
        with_location = 0
        without_location = 0
        in_motion = 0
        stationary = 0
        for item in items:
            atype = item.get("asset_type", "unknown")
            lat = item.get("current_latitude")
            lon = item.get("current_longitude")
            motion = item.get("motion_detected", False)
            by_type[atype] = by_type.get(atype, 0) + 1
            if lat and lon:
                with_location += 1
            else:
                without_location += 1
            if motion:
                in_motion += 1
            else:
                stationary += 1
        return {
            "total_assets": len(items),
            "with_location": with_location,
            "without_location": without_location,
            "in_motion": in_motion,
            "stationary": stationary,
            "by_asset_type": by_type,
        }

    def device_health(self) -> dict:
        """Check tracking device health across fleet."""
        items = self.list_unbound()
        battery_levels: list[float] = []
        signal_strengths: list[float] = []
        low_battery = 0
        low_signal = 0
        for item in items:
            battery = float(item.get("battery_level_pct", 0))
            signal = float(item.get("signal_strength_pct", 0))
            if battery > 0:
                battery_levels.append(battery)
                if battery < 20:
                    low_battery += 1
            if signal > 0:
                signal_strengths.append(signal)
                if signal < 30:
                    low_signal += 1
        avg_battery = (
            round(
                sum(battery_levels) / len(battery_levels),
                1,
            )
            if battery_levels
            else 0.0
        )
        avg_signal = (
            round(
                sum(signal_strengths) / len(signal_strengths),
                1,
            )
            if signal_strengths
            else 0.0
        )
        return {
            "total_devices": len(items),
            "avg_battery_pct": avg_battery,
            "avg_signal_pct": avg_signal,
            "low_battery_count": low_battery,
            "low_signal_count": low_signal,
        }

    def utilization_report(self) -> dict:
        """Report on asset utilization rates."""
        items = self.list_unbound()
        by_type: dict[str, dict] = {}
        total_cost = 0.0
        total_hours = 0.0
        for item in items:
            atype = item.get("asset_type", "unknown")
            hours = float(item.get("utilization_hours", 0))
            cost = float(item.get("purchase_cost", 0))
            condition = item.get("condition", "unknown")
            total_cost += cost
            total_hours += hours
            if atype not in by_type:
                by_type[atype] = {
                    "count": 0,
                    "total_hours": 0.0,
                    "total_cost": 0.0,
                    "conditions": {},
                }
            by_type[atype]["count"] += 1
            by_type[atype]["total_hours"] += hours
            by_type[atype]["total_cost"] += cost
            conds = by_type[atype]["conditions"]
            conds[condition] = conds.get(condition, 0) + 1
        result: list[dict] = []
        for atype, data in by_type.items():
            count = data["count"]
            avg_hours = round(data["total_hours"] / count, 1)
            result.append(
                {
                    "asset_type": atype,
                    "count": count,
                    "avg_utilization_hours": avg_hours,
                    "total_cost": round(data["total_cost"], 2),
                    "conditions": data["conditions"],
                }
            )
        result.sort(
            key=lambda x: x["avg_utilization_hours"],
            reverse=True,
        )
        return {
            "total_assets": len(items),
            "total_purchase_cost": round(total_cost, 2),
            "total_utilization_hours": round(total_hours, 1),
            "by_asset_type": result,
        }

    def geofence_compliance(self) -> dict:
        """Check asset geofence compliance."""
        items = self.list_unbound()
        in_geofence = 0
        out_of_geofence = 0
        no_geofence = 0
        assigned_location: dict[str, int] = {}
        for item in items:
            gfence = item.get("geofence_id", "")
            loc = item.get("assigned_location", "")
            lat = item.get("current_latitude")
            if gfence and lat:
                in_geofence += 1
            elif gfence:
                out_of_geofence += 1
            else:
                no_geofence += 1
            if loc:
                assigned_location[loc] = assigned_location.get(loc, 0) + 1
        total = len(items)
        return {
            "total_assets": total,
            "in_geofence": in_geofence,
            "out_of_geofence": out_of_geofence,
            "no_geofence_assigned": no_geofence,
            "compliance_rate": (round(in_geofence / total * 100, 1) if total > 0 else 0.0),
            "by_assigned_location": assigned_location,
        }

    def update_condition(self, asset_id: str, condition: str) -> dict:
        """Update the condition of a tracked asset."""
        valid_conditions = {"excellent", "good", "fair", "poor", "decommissioned"}
        if condition not in valid_conditions:
            raise ValidationError(f"condition must be one of: {valid_conditions}")
        with self._guarded_write("update_condition", asset_id) as items:
            item = next(
                (i for i in items if i["id"] == asset_id),
                None,
            )
            if not item:
                raise NotFoundError(f"Asset {asset_id} not found")
            item["condition"] = condition
            item["updated_at"] = current_timestamp()
        self._audit(
            "update_condition",
            asset_id,
            {"condition": condition},
        )
        return item
