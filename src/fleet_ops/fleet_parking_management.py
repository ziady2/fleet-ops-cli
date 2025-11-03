"""Fleet parking management and allocation."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetParkingManagementManager(BaseManager):
    """Fleet parking space management and allocation."""

    COLLECTION_NAME = "fleet_parking_management"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"lot_name", "location", "capacity"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("lot_name", "")) > 200:
            raise ValidationError("lot_name too long (max 200)")
        if len(data.get("location", "")) > 300:
            raise ValidationError("location too long (max 300)")
        cap = data.get("capacity", 0)
        if not isinstance(cap, (int, float)) or cap < 0:
            raise ValidationError("capacity must be non-negative")

    def _allowed_fields(self) -> set:
        return {
            "assigned_vehicles",
            "capacity",
            "hourly_rate",
            "lot_name",
            "location",
            "lot_type",
            "monthly_cost",
            "notes",
            "occupied_spaces",
            "operating_hours",
            "reserved_spaces",
            "security_level",
            "surface_type",
            "tags",
        }

    def utilization_overview(self) -> dict:
        """Overview of parking lot utilization."""
        items = self.list_unbound()
        total_capacity = 0
        total_occupied = 0
        total_reserved = 0
        by_type: dict[str, dict] = {}
        for item in items:
            cap = int(item.get("capacity", 0))
            occupied = int(item.get("occupied_spaces", 0))
            reserved = int(item.get("reserved_spaces", 0))
            lot_type = item.get("lot_type", "general")
            total_capacity += cap
            total_occupied += occupied
            total_reserved += reserved
            if lot_type not in by_type:
                by_type[lot_type] = {
                    "capacity": 0,
                    "occupied": 0,
                }
            by_type[lot_type]["capacity"] += cap
            by_type[lot_type]["occupied"] += occupied
        result: list[dict] = []
        for lt, data in by_type.items():
            util = round(data["occupied"] / data["capacity"] * 100, 1) if data["capacity"] > 0 else 0.0
            result.append(
                {
                    "lot_type": lt,
                    "capacity": data["capacity"],
                    "occupied": data["occupied"],
                    "utilization_pct": util,
                }
            )
        fleet_util = round(total_occupied / total_capacity * 100, 1) if total_capacity > 0 else 0.0
        return {
            "total_capacity": total_capacity,
            "total_occupied": total_occupied,
            "total_reserved": total_reserved,
            "fleet_utilization_pct": fleet_util,
            "by_lot_type": result,
        }

    def cost_analysis(self) -> dict:
        """Analyze parking costs across the fleet."""
        items = self.list_unbound()
        total_monthly = 0.0
        by_location: dict[str, float] = {}
        cost_per_space: list[dict] = []
        for item in items:
            monthly = float(item.get("monthly_cost", 0))
            location = item.get("location", "unknown")
            cap = int(item.get("capacity", 0))
            total_monthly += monthly
            by_location[location] = by_location.get(location, 0) + monthly
            if cap > 0:
                cost_per_space.append(
                    {
                        "lot_name": item.get("lot_name", ""),
                        "cost_per_space": round(monthly / cap, 2),
                        "capacity": cap,
                    }
                )
        cost_per_space.sort(key=lambda x: x["cost_per_space"], reverse=True)
        return {
            "total_monthly_cost": round(total_monthly, 2),
            "annual_cost": round(total_monthly * 12, 2),
            "by_location": {k: round(v, 2) for k, v in by_location.items()},
            "highest_cost_per_space": cost_per_space[:5],
        }

    def availability_report(self) -> dict:
        """Report on parking availability."""
        items = self.list_unbound()
        available_lots: list[dict] = []
        full_lots: list[dict] = []
        for item in items:
            cap = int(item.get("capacity", 0))
            occupied = int(item.get("occupied_spaces", 0))
            available = max(0, cap - occupied)
            entry = {
                "lot_name": item.get("lot_name", ""),
                "location": item.get("location", ""),
                "available_spaces": available,
                "capacity": cap,
            }
            if available > 0:
                available_lots.append(entry)
            else:
                full_lots.append(entry)
        available_lots.sort(key=lambda x: x["available_spaces"], reverse=True)
        return {
            "lots_with_space": len(available_lots),
            "full_lots": len(full_lots),
            "available": available_lots[:10],
        }

    def security_summary(self) -> dict:
        """Summarize parking lot security levels."""
        items = self.list_unbound()
        by_security: dict[str, int] = {}
        for item in items:
            sec = item.get("security_level", "basic")
            by_security[sec] = by_security.get(sec, 0) + 1
        return {"by_security_level": by_security}

    def assign_vehicle(self, lot_id: str, vehicle_id: str) -> dict:
        """Assign a vehicle to a parking lot."""
        if len(vehicle_id) > 100:
            raise ValidationError("vehicle_id too long (max 100)")
        with self._guarded_write("assign_vehicle", lot_id) as items:
            item = next((i for i in items if i["id"] == lot_id), None)
            if not item:
                raise NotFoundError(f"Lot {lot_id} not found")
            assigned = item.get("assigned_vehicles", [])
            if not isinstance(assigned, list):
                assigned = []
            if vehicle_id not in assigned:
                assigned.append(vehicle_id)
            item["assigned_vehicles"] = assigned
            item["occupied_spaces"] = len(assigned)
            item["updated_at"] = current_timestamp()
        self._audit(
            "assign_vehicle",
            lot_id,
            {"vehicle_id": vehicle_id},
        )
        return item
