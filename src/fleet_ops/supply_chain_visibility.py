"""Supply chain visibility and tracking."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class SupplyChainVisibilityManager(BaseManager):
    """Supply chain visibility and end-to-end tracking."""

    COLLECTION_NAME = "supply_chain"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"order_id", "origin", "destination"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("order_id", "")) > 100:
            raise ValidationError("order_id too long (max 100)")
        if len(data.get("origin", "")) > 300:
            raise ValidationError("origin too long (max 300)")
        if len(data.get("destination", "")) > 300:
            raise ValidationError("destination too long (max 300)")
        if len(data.get("customer_name", "")) > 200:
            raise ValidationError("customer_name too long (max 200)")

    def _allowed_fields(self) -> set:
        return {
            "actual_arrival",
            "carrier",
            "checkpoint_count",
            "current_checkpoint",
            "current_location",
            "customer_name",
            "delay_hours",
            "destination",
            "distance_km",
            "estimated_arrival",
            "handoff_count",
            "last_scan_time",
            "notes",
            "order_id",
            "origin",
            "priority",
            "shipment_value",
            "tags",
            "transit_days",
            "vehicle_id",
            "weight_kg",
        }

    def pipeline_overview(self) -> dict:
        """Overview of entire supply chain pipeline."""
        items = self.list_unbound()
        in_transit = 0
        delivered = 0
        delayed = 0
        total_value = 0.0
        total_weight = 0.0
        for item in items:
            delay = float(item.get("delay_hours", 0))
            actual = item.get("actual_arrival", "")
            value = float(item.get("shipment_value", 0))
            weight = float(item.get("weight_kg", 0))
            total_value += value
            total_weight += weight
            if actual:
                delivered += 1
            else:
                in_transit += 1
                if delay > 0:
                    delayed += 1
        total = len(items)
        on_time = delivered
        return {
            "total_shipments": total,
            "in_transit": in_transit,
            "delivered": delivered,
            "delayed": delayed,
            "on_time_pct": (round(on_time / total * 100, 1) if total > 0 else 0.0),
            "total_value": round(total_value, 2),
            "total_weight_kg": round(total_weight, 2),
        }

    def carrier_performance(self) -> dict:
        """Analyze carrier performance across shipments."""
        items = self.list_unbound()
        by_carrier: dict[str, dict] = {}
        for item in items:
            carrier = item.get("carrier", "unknown")
            delay = float(item.get("delay_hours", 0))
            value = float(item.get("shipment_value", 0))
            transit = float(item.get("transit_days", 0))
            distance = float(item.get("distance_km", 0))
            if carrier not in by_carrier:
                by_carrier[carrier] = {
                    "shipments": 0,
                    "total_delay": 0.0,
                    "delays": 0,
                    "total_value": 0.0,
                    "total_transit": 0.0,
                    "total_distance": 0.0,
                }
            by_carrier[carrier]["shipments"] += 1
            by_carrier[carrier]["total_delay"] += delay
            by_carrier[carrier]["total_value"] += value
            by_carrier[carrier]["total_transit"] += transit
            by_carrier[carrier]["total_distance"] += distance
            if delay > 0:
                by_carrier[carrier]["delays"] += 1
        result: list[dict] = []
        for carrier, data in by_carrier.items():
            count = data["shipments"]
            on_time_pct = round(
                (count - data["delays"]) / count * 100,
                1,
            )
            avg_transit = round(data["total_transit"] / count, 1) if count > 0 else 0.0
            avg_delay = (
                round(
                    data["total_delay"] / data["delays"],
                    1,
                )
                if data["delays"] > 0
                else 0.0
            )
            result.append(
                {
                    "carrier": carrier,
                    "shipments": count,
                    "on_time_pct": on_time_pct,
                    "avg_transit_days": avg_transit,
                    "avg_delay_hours": avg_delay,
                    "total_value": round(data["total_value"], 2),
                }
            )
        result.sort(key=lambda x: x["on_time_pct"], reverse=True)
        return {"carriers": result}

    def checkpoint_analysis(self) -> dict:
        """Analyze shipment checkpoint progression."""
        items = self.list_unbound()
        total_checkpoints = 0
        total_handoffs = 0
        stuck: list[dict] = []
        for item in items:
            checkpoints = int(item.get("checkpoint_count", 0))
            current = int(item.get("current_checkpoint", 0))
            handoffs = int(item.get("handoff_count", 0))
            total_checkpoints += checkpoints
            total_handoffs += handoffs
            if checkpoints > 0:
                progress = round(current / checkpoints * 100, 1)
            else:
                progress = 0.0
            if progress < 50 and not item.get("actual_arrival"):
                stuck.append(
                    {
                        "order_id": item.get("order_id", ""),
                        "progress_pct": progress,
                        "current_location": item.get("current_location", ""),
                        "delay_hours": float(item.get("delay_hours", 0)),
                    }
                )
        stuck.sort(key=lambda x: x["progress_pct"])
        return {
            "total_checkpoints": total_checkpoints,
            "total_handoffs": total_handoffs,
            "avg_checkpoints_per_shipment": (round(total_checkpoints / len(items), 1) if items else 0.0),
            "stuck_shipments": stuck[:10],
        }

    def value_at_risk(self) -> dict:
        """Calculate value at risk from delayed or stuck shipments."""
        items = self.list_unbound()
        at_risk: list[dict] = []
        total_at_risk_value = 0.0
        for item in items:
            delay = float(item.get("delay_hours", 0))
            value = float(item.get("shipment_value", 0))
            priority = item.get("priority", "normal")
            actual = item.get("actual_arrival", "")
            if delay > 0 and not actual:
                risk_multiplier = 1.5 if priority == "critical" else 1.2 if priority == "high" else 1.0
                risk_value = round(
                    value * min(delay / 24, 1) * risk_multiplier,
                    2,
                )
                total_at_risk_value += risk_value
                at_risk.append(
                    {
                        "order_id": item.get("order_id", ""),
                        "shipment_value": value,
                        "risk_value": risk_value,
                        "delay_hours": delay,
                        "priority": priority,
                        "customer": item.get("customer_name", ""),
                    }
                )
        at_risk.sort(key=lambda x: x["risk_value"], reverse=True)
        return {
            "shipments_at_risk": len(at_risk),
            "total_value_at_risk": round(total_at_risk_value, 2),
            "highest_risk": at_risk[:5],
        }

    def update_checkpoint(self, record_id: str, checkpoint: int) -> dict:
        """Update shipment checkpoint progress."""
        if checkpoint < 0:
            raise ValidationError("Checkpoint cannot be negative")
        with self._guarded_write("update_checkpoint", record_id) as items:
            item = next(
                (i for i in items if i["id"] == record_id),
                None,
            )
            if not item:
                raise NotFoundError(f"Shipment {record_id} not found")
            total = int(item.get("checkpoint_count", 0))
            if total > 0 and checkpoint > total:
                raise ValidationError(f"Checkpoint {checkpoint} exceeds total {total}")
            item["current_checkpoint"] = checkpoint
            item["updated_at"] = current_timestamp()
        self._audit(
            "update_checkpoint",
            record_id,
            {"checkpoint": checkpoint},
        )
        return item
