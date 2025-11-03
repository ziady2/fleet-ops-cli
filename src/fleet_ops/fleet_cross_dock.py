"""Fleet cross-docking operations management."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetCrossDockManager(BaseManager):
    """Fleet cross-docking operations and scheduling."""

    COLLECTION_NAME = "fleet_cross_dock"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"facility_id", "shipment_id", "dock_door"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("facility_id", "")) > 100:
            raise ValidationError("facility_id too long (max 100)")
        if len(data.get("shipment_id", "")) > 100:
            raise ValidationError("shipment_id too long (max 100)")
        if len(data.get("dock_door", "")) > 20:
            raise ValidationError("dock_door too long (max 20)")

    def _allowed_fields(self) -> set:
        return {
            "arrival_time",
            "carrier_id",
            "departure_time",
            "dock_door",
            "facility_id",
            "handling_time_min",
            "inbound_trailer",
            "notes",
            "outbound_trailer",
            "pallet_count",
            "processing_status",
            "shipment_id",
            "tags",
            "transfer_type",
            "weight_kg",
        }

    def throughput_overview(self) -> dict:
        """Overview of cross-dock throughput."""
        items = self.list_unbound()
        total_pallets = 0
        total_weight = 0.0
        by_facility: dict[str, dict] = {}
        for item in items:
            pallets = int(item.get("pallet_count", 0))
            weight = float(item.get("weight_kg", 0))
            facility = item.get("facility_id", "unknown")
            total_pallets += pallets
            total_weight += weight
            if facility not in by_facility:
                by_facility[facility] = {"shipments": 0, "pallets": 0, "weight": 0.0}
            by_facility[facility]["shipments"] += 1
            by_facility[facility]["pallets"] += pallets
            by_facility[facility]["weight"] += weight
        result: list[dict] = []
        for facility, data in by_facility.items():
            result.append(
                {
                    "facility_id": facility,
                    "shipments": data["shipments"],
                    "total_pallets": data["pallets"],
                    "total_weight_kg": round(data["weight"], 1),
                }
            )
        return {
            "total_shipments": len(items),
            "total_pallets": total_pallets,
            "total_weight_kg": round(total_weight, 1),
            "by_facility": result,
        }

    def processing_efficiency(self) -> dict:
        """Analyze processing efficiency at docks."""
        items = self.list_unbound()
        handling_times: list[float] = []
        by_door: dict[str, list[float]] = {}
        for item in items:
            ht = float(item.get("handling_time_min", 0))
            door = item.get("dock_door", "unknown")
            if ht > 0:
                handling_times.append(ht)
                if door not in by_door:
                    by_door[door] = []
                by_door[door].append(ht)
        door_avg: list[dict] = []
        for door, times in by_door.items():
            door_avg.append(
                {
                    "dock_door": door,
                    "avg_handling_min": round(sum(times) / len(times), 1),
                    "shipments": len(times),
                }
            )
        door_avg.sort(key=lambda x: x["avg_handling_min"])
        return {
            "avg_handling_min": (round(sum(handling_times) / len(handling_times), 1) if handling_times else 0.0),
            "by_dock_door": door_avg,
        }

    def transfer_analysis(self) -> dict:
        """Analyze transfer types at cross-dock."""
        items = self.list_unbound()
        by_type: dict[str, dict] = {}
        for item in items:
            ttype = item.get("transfer_type", "direct")
            pallets = int(item.get("pallet_count", 0))
            if ttype not in by_type:
                by_type[ttype] = {"count": 0, "pallets": 0}
            by_type[ttype]["count"] += 1
            by_type[ttype]["pallets"] += pallets
        result: list[dict] = []
        for ttype, data in by_type.items():
            result.append(
                {
                    "transfer_type": ttype,
                    "shipments": data["count"],
                    "total_pallets": data["pallets"],
                }
            )
        return {"by_transfer_type": result}

    def carrier_performance(self) -> dict:
        """Analyze carrier performance at cross-dock."""
        items = self.list_unbound()
        by_carrier: dict[str, dict] = {}
        for item in items:
            carrier = item.get("carrier_id", "unknown")
            ht = float(item.get("handling_time_min", 0))
            if carrier not in by_carrier:
                by_carrier[carrier] = {"shipments": 0, "handling_times": []}
            by_carrier[carrier]["shipments"] += 1
            if ht > 0:
                by_carrier[carrier]["handling_times"].append(ht)
        result: list[dict] = []
        for carrier, data in by_carrier.items():
            avg_ht = (
                round(sum(data["handling_times"]) / len(data["handling_times"]), 1) if data["handling_times"] else 0.0
            )
            result.append(
                {
                    "carrier_id": carrier,
                    "shipments": data["shipments"],
                    "avg_handling_min": avg_ht,
                }
            )
        result.sort(key=lambda x: x["avg_handling_min"])
        return {"carriers": result}

    def complete_processing(self, shipment_id: str) -> dict:
        """Mark a cross-dock shipment as processed."""
        with self._guarded_write("complete_processing", shipment_id) as items:
            item = next((i for i in items if i["id"] == shipment_id), None)
            if not item:
                raise NotFoundError(f"Shipment {shipment_id} not found")
            item["processing_status"] = "completed"
            item["departure_time"] = current_timestamp()
            item["updated_at"] = current_timestamp()
        self._audit("complete_processing", shipment_id, {})
        return item
