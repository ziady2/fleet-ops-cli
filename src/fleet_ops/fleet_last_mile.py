"""Fleet last-mile delivery management."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetLastMileManager(BaseManager):
    """Fleet last-mile delivery optimization."""

    COLLECTION_NAME = "fleet_last_mile"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"delivery_id", "customer_address", "delivery_zone"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("delivery_id", "")) > 100:
            raise ValidationError("delivery_id too long (max 100)")
        if len(data.get("customer_address", "")) > 500:
            raise ValidationError("customer_address too long (max 500)")
        if len(data.get("delivery_zone", "")) > 100:
            raise ValidationError("delivery_zone too long (max 100)")

    def _allowed_fields(self) -> set:
        return {
            "attempt_count",
            "customer_address",
            "customer_feedback_score",
            "delivery_id",
            "delivery_proof",
            "delivery_window",
            "delivery_zone",
            "distance_km",
            "driver_id",
            "failed_reason",
            "notes",
            "on_time",
            "package_count",
            "tags",
            "time_at_door_sec",
            "vehicle_type",
        }

    def delivery_overview(self) -> dict:
        """Overview of last-mile delivery performance."""
        items = self.list_unbound()
        on_time = 0
        late = 0
        total_packages = 0
        by_zone: dict[str, dict] = {}
        for item in items:
            is_on_time = item.get("on_time", True)
            packages = int(item.get("package_count", 1))
            zone = item.get("delivery_zone", "unknown")
            total_packages += packages
            if is_on_time:
                on_time += 1
            else:
                late += 1
            if zone not in by_zone:
                by_zone[zone] = {"deliveries": 0, "on_time": 0}
            by_zone[zone]["deliveries"] += 1
            if is_on_time:
                by_zone[zone]["on_time"] += 1
        total = len(items)
        result: list[dict] = []
        for zone, data in by_zone.items():
            rate = round(data["on_time"] / data["deliveries"] * 100, 1) if data["deliveries"] > 0 else 0.0
            result.append(
                {
                    "zone": zone,
                    "deliveries": data["deliveries"],
                    "on_time_rate_pct": rate,
                }
            )
        return {
            "total_deliveries": total,
            "total_packages": total_packages,
            "on_time_rate_pct": (round(on_time / total * 100, 1) if total > 0 else 0.0),
            "by_zone": result,
        }

    def failed_delivery_analysis(self) -> dict:
        """Analyze failed deliveries."""
        items = self.list_unbound()
        by_reason: dict[str, int] = {}
        failed_list: list[dict] = []
        for item in items:
            reason = item.get("failed_reason", "")
            if reason:
                by_reason[reason] = by_reason.get(reason, 0) + 1
                attempts = int(item.get("attempt_count", 1))
                failed_list.append(
                    {
                        "delivery_id": item.get("delivery_id", ""),
                        "zone": item.get("delivery_zone", ""),
                        "reason": reason,
                        "attempts": attempts,
                    }
                )
        failed_list.sort(key=lambda x: x["attempts"], reverse=True)
        return {
            "total_failed": len(failed_list),
            "by_reason": by_reason,
            "details": failed_list[:10],
        }

    def customer_satisfaction(self) -> dict:
        """Analyze customer feedback scores."""
        items = self.list_unbound()
        scores: list[float] = []
        by_zone: dict[str, list[float]] = {}
        for item in items:
            score = float(item.get("customer_feedback_score", 0))
            zone = item.get("delivery_zone", "unknown")
            if score > 0:
                scores.append(score)
                if zone not in by_zone:
                    by_zone[zone] = []
                by_zone[zone].append(score)
        result: list[dict] = []
        for zone, zscores in by_zone.items():
            result.append(
                {
                    "zone": zone,
                    "avg_score": round(sum(zscores) / len(zscores), 2),
                    "responses": len(zscores),
                }
            )
        result.sort(key=lambda x: x["avg_score"])
        return {
            "avg_feedback_score": (round(sum(scores) / len(scores), 2) if scores else 0.0),
            "by_zone": result,
        }

    def door_time_analysis(self) -> dict:
        """Analyze time at door statistics."""
        items = self.list_unbound()
        door_times: list[float] = []
        by_zone: dict[str, list[float]] = {}
        for item in items:
            dt = float(item.get("time_at_door_sec", 0))
            zone = item.get("delivery_zone", "unknown")
            if dt > 0:
                door_times.append(dt)
                if zone not in by_zone:
                    by_zone[zone] = []
                by_zone[zone].append(dt)
        result: list[dict] = []
        for zone, times in by_zone.items():
            result.append(
                {
                    "zone": zone,
                    "avg_time_sec": round(sum(times) / len(times), 1),
                }
            )
        return {
            "avg_door_time_sec": (round(sum(door_times) / len(door_times), 1) if door_times else 0.0),
            "by_zone": result,
        }

    def mark_delivered(self, delivery_id: str, proof: str) -> dict:
        """Mark a delivery as completed with proof."""
        if len(proof) > 500:
            raise ValidationError("Proof too long (max 500)")
        with self._guarded_write("mark_delivered", delivery_id) as items:
            item = next((i for i in items if i["id"] == delivery_id), None)
            if not item:
                raise NotFoundError(f"Delivery {delivery_id} not found")
            item["delivery_proof"] = proof
            item["on_time"] = True
            item["updated_at"] = current_timestamp()
        self._audit("mark_delivered", delivery_id, {})
        return item
