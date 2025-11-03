"""Fleet multi-modal transport management."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetMultiModalTransportManager(BaseManager):
    """Fleet multi-modal transport coordination."""

    COLLECTION_NAME = "fleet_multi_modal_transport"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"shipment_id", "primary_mode", "origin"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("shipment_id", "")) > 100:
            raise ValidationError("shipment_id too long (max 100)")
        if len(data.get("primary_mode", "")) > 50:
            raise ValidationError("primary_mode too long (max 50)")
        if len(data.get("origin", "")) > 200:
            raise ValidationError("origin too long (max 200)")

    def _allowed_fields(self) -> set:
        return {
            "carbon_offset_kg",
            "cost_per_mode",
            "current_mode",
            "destination",
            "interchange_count",
            "interchange_points",
            "modes_used",
            "notes",
            "origin",
            "primary_mode",
            "shipment_id",
            "tags",
            "total_cost",
            "total_distance_km",
            "transit_time_hours",
        }

    def transport_overview(self) -> dict:
        """Overview of multi-modal transport operations."""
        items = self.list_unbound()
        by_mode: dict[str, int] = {}
        total_distance = 0.0
        total_cost = 0.0
        total_carbon = 0.0
        for item in items:
            mode = item.get("primary_mode", "road")
            distance = float(item.get("total_distance_km", 0))
            cost = float(item.get("total_cost", 0))
            carbon = float(item.get("carbon_offset_kg", 0))
            by_mode[mode] = by_mode.get(mode, 0) + 1
            total_distance += distance
            total_cost += cost
            total_carbon += carbon
        return {
            "total_shipments": len(items),
            "total_distance_km": round(total_distance, 1),
            "total_cost": round(total_cost, 2),
            "total_carbon_offset_kg": round(total_carbon, 1),
            "by_primary_mode": by_mode,
        }

    def interchange_analysis(self) -> dict:
        """Analyze interchange points and frequencies."""
        items = self.list_unbound()
        total_interchanges = 0
        multi_modal: list[dict] = []
        for item in items:
            count = int(item.get("interchange_count", 0))
            total_interchanges += count
            modes = item.get("modes_used", "")
            if count > 0:
                multi_modal.append(
                    {
                        "shipment_id": item.get("shipment_id", ""),
                        "interchanges": count,
                        "modes": modes,
                        "transit_hours": float(item.get("transit_time_hours", 0)),
                    }
                )
        multi_modal.sort(key=lambda x: x["interchanges"], reverse=True)
        return {
            "total_interchanges": total_interchanges,
            "multi_modal_shipments": len(multi_modal),
            "most_interchanges": multi_modal[:10],
        }

    def cost_by_mode(self) -> dict:
        """Break down costs by transport mode."""
        items = self.list_unbound()
        mode_costs: dict[str, dict] = {}
        for item in items:
            mode = item.get("primary_mode", "road")
            cost = float(item.get("total_cost", 0))
            distance = float(item.get("total_distance_km", 0))
            if mode not in mode_costs:
                mode_costs[mode] = {"total_cost": 0.0, "total_km": 0.0, "count": 0}
            mode_costs[mode]["total_cost"] += cost
            mode_costs[mode]["total_km"] += distance
            mode_costs[mode]["count"] += 1
        result: list[dict] = []
        for mode, data in mode_costs.items():
            cpk = round(data["total_cost"] / data["total_km"], 3) if data["total_km"] > 0 else 0.0
            result.append(
                {
                    "mode": mode,
                    "shipments": data["count"],
                    "total_cost": round(data["total_cost"], 2),
                    "cost_per_km": cpk,
                }
            )
        result.sort(key=lambda x: x["cost_per_km"])
        return {"cost_by_mode": result}

    def transit_time_analysis(self) -> dict:
        """Analyze transit times across modes."""
        items = self.list_unbound()
        transit_times: list[dict] = []
        for item in items:
            hours = float(item.get("transit_time_hours", 0))
            if hours > 0:
                transit_times.append(
                    {
                        "shipment_id": item.get("shipment_id", ""),
                        "mode": item.get("primary_mode", ""),
                        "transit_hours": hours,
                        "distance_km": float(item.get("total_distance_km", 0)),
                    }
                )
        transit_times.sort(key=lambda x: x["transit_hours"], reverse=True)
        avg_transit = (
            round(sum(t["transit_hours"] for t in transit_times) / len(transit_times), 1) if transit_times else 0.0
        )
        return {
            "avg_transit_hours": avg_transit,
            "longest_transits": transit_times[:10],
        }

    def switch_mode(self, record_id: str, new_mode: str) -> dict:
        """Switch the current transport mode."""
        valid_modes = {"road", "rail", "sea", "air", "inland_waterway"}
        if new_mode not in valid_modes:
            raise ValidationError(f"Invalid mode. Must be: {valid_modes}")
        with self._guarded_write("switch_mode", record_id) as items:
            item = next((i for i in items if i["id"] == record_id), None)
            if not item:
                raise NotFoundError(f"Shipment {record_id} not found")
            interchange = int(item.get("interchange_count", 0))
            item["current_mode"] = new_mode
            item["interchange_count"] = interchange + 1
            item["updated_at"] = current_timestamp()
        self._audit("switch_mode", record_id, {"new_mode": new_mode})
        return item
