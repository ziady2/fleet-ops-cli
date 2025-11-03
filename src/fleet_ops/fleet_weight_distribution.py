"""Fleet domain module: FleetWeightDistributionManager."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetWeightDistributionManager(BaseManager):
    """Manager for fleet payload weight distribution analysis."""

    COLLECTION_NAME = "fleet_weight_distribution"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"vehicle_id", "total_payload_kg", "front_axle_kg", "rear_axle_kg"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("vehicle_id", "")) > 50:
            raise ValidationError("vehicle_id too long (max 50)")
        for field in ("total_payload_kg", "front_axle_kg", "rear_axle_kg"):
            val = data.get(field, 0)
            if not isinstance(val, (int, float)) or val < 0:
                raise ValidationError(f"{field} cannot be negative")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        return {
            "vehicle_id",
            "total_payload_kg",
            "front_axle_kg",
            "rear_axle_kg",
            "max_front_axle_kg",
            "max_rear_axle_kg",
            "max_gvw_kg",
            "wheelbase_mm",
            "cog_position_pct",
            "trailer_id",
            "load_secured",
            "measured_by",
            "notes",
            "tags",
        }

    def calculate_weight_distribution(self, record_id: str) -> dict:
        """Calculate weight distribution percentages and check limits."""
        item = self.get(record_id)
        if not item:
            raise NotFoundError(f"Record {record_id} not found")
        front = item.get("front_axle_kg", 0)
        rear = item.get("rear_axle_kg", 0)
        total = front + rear
        if total <= 0:
            return {"record_id": record_id, "error": "No weight recorded"}
        front_pct = (front / total) * 100
        rear_pct = (rear / total) * 100
        max_front = item.get("max_front_axle_kg", 0)
        max_rear = item.get("max_rear_axle_kg", 0)
        max_gvw = item.get("max_gvw_kg", 0)
        violations = []
        if isinstance(max_front, (int, float)) and max_front > 0 and front > max_front:
            violations.append(
                {"axle": "front", "actual": front, "limit": max_front, "over_by_kg": round(front - max_front, 2)}
            )
        if isinstance(max_rear, (int, float)) and max_rear > 0 and rear > max_rear:
            violations.append(
                {"axle": "rear", "actual": rear, "limit": max_rear, "over_by_kg": round(rear - max_rear, 2)}
            )
        if isinstance(max_gvw, (int, float)) and max_gvw > 0 and total > max_gvw:
            violations.append(
                {"axle": "gvw", "actual": total, "limit": max_gvw, "over_by_kg": round(total - max_gvw, 2)}
            )
        balance_ratio = front / rear if rear > 0 else 0
        ideal_range = (0.3, 0.5)
        balanced = ideal_range[0] <= balance_ratio <= ideal_range[1]
        return {
            "record_id": record_id,
            "total_weight_kg": round(total, 2),
            "front_pct": round(front_pct, 2),
            "rear_pct": round(rear_pct, 2),
            "balance_ratio": round(balance_ratio, 4),
            "is_balanced": balanced,
            "violations": violations,
            "compliant": len(violations) == 0,
        }

    def get_overweight_records(self) -> list[dict]:
        """Records exceeding any weight limit."""
        items = self.list_unbound()
        result = []
        for item in items:
            front = item.get("front_axle_kg", 0)
            rear = item.get("rear_axle_kg", 0)
            max_f = item.get("max_front_axle_kg", 0)
            max_r = item.get("max_rear_axle_kg", 0)
            max_g = item.get("max_gvw_kg", 0)
            over = False
            if isinstance(max_f, (int, float)) and max_f > 0 and isinstance(front, (int, float)) and front > max_f:
                over = True
            if isinstance(max_r, (int, float)) and max_r > 0 and isinstance(rear, (int, float)) and rear > max_r:
                over = True
            if isinstance(max_g, (int, float)) and max_g > 0:
                total = (front if isinstance(front, (int, float)) else 0) + (
                    rear if isinstance(rear, (int, float)) else 0
                )
                if total > max_g:
                    over = True
            if over:
                result.append(item)
        return result

    def verify_load(self, record_id: str, verified_weight_kg: float) -> dict:
        if verified_weight_kg < 0:
            raise ValidationError("Weight cannot be negative")
        with self._guarded_write("verify_load", record_id) as items:
            item = next((i for i in items if i["id"] == record_id), None)
            if not item:
                raise NotFoundError(f"Record {record_id} not found")
            item["total_payload_kg"] = verified_weight_kg
            item["load_secured"] = True
            item["updated_at"] = current_timestamp()
        self._audit("verify_load", record_id, {"verified_weight_kg": verified_weight_kg})
        return item

    def get_fleet_avg_load(self) -> float:
        items = self.list_unbound()
        weights = [i["total_payload_kg"] for i in items if isinstance(i.get("total_payload_kg"), (int, float))]
        if not weights:
            return 0.0
        return round(sum(weights) / len(weights), 2)
