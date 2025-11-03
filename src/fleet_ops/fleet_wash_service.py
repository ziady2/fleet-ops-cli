"""Fleet domain module: FleetWashServiceManager."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetWashServiceManager(BaseManager):
    """Manager for fleet wash service operations."""

    COLLECTION_NAME = "fleet_wash_service"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"location", "scheduled_date", "vehicle_id", "wash_type"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("vehicle_id", "")) > 50:
            raise ValidationError("vehicle_id too long (max 50)")
        if len(data.get("wash_type", "")) > 50:
            raise ValidationError("wash_type too long (max 50)")
        if len(data.get("location", "")) > 200:
            raise ValidationError("location too long (max 200)")
        if len(data.get("detergent_type", "")) > 100:
            raise ValidationError("detergent_type too long (max 100)")
        if len(data.get("technician_name", "")) > 100:
            raise ValidationError("technician_name too long (max 100)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        return {
            "completed_date",
            "condition_after",
            "condition_before",
            "cost",
            "detergent_type",
            "interior_cleaned",
            "location",
            "notes",
            "scheduled_date",
            "tags",
            "technician_name",
            "vehicle_id",
            "wash_type",
            "water_liters_used",
        }

    def complete_wash(self, wash_id: str, condition_after: str) -> dict:
        valid_conditions = {"excellent", "good", "fair", "needs_attention"}
        if condition_after not in valid_conditions:
            raise ValidationError(f"Invalid condition: {condition_after}")
        with self._guarded_write("complete_wash", wash_id) as items:
            item = next((i for i in items if i["id"] == wash_id), None)
            if not item:
                raise NotFoundError(f"FleetWashServiceManager item {wash_id} not found")
            item["condition_after"] = condition_after
            item["completed_date"] = current_timestamp()
            item["updated_at"] = current_timestamp()
        self._audit("complete_wash", wash_id, {"condition_after": condition_after})
        return item

    def get_washes_by_vehicle(self, vehicle_id: str) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if i.get("vehicle_id") == vehicle_id]

    def get_pending_washes(self) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if not i.get("completed_date")]

    def calculate_total_water_usage(self) -> float:
        items = self.list_unbound()
        return sum(i.get("water_liters_used", 0) for i in items if isinstance(i.get("water_liters_used"), (int, float)))

    def calculate_avg_wash_cost(self) -> float:
        items = self.list_unbound()
        costs = [i["cost"] for i in items if isinstance(i.get("cost"), (int, float))]
        if not costs:
            return 0.0
        return sum(costs) / len(costs)
