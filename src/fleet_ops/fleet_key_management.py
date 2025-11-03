"""Fleet domain module: FleetKeyManagementManager."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetKeyManagementManager(BaseManager):
    """Manager for fleet key management operations."""

    COLLECTION_NAME = "fleet_key_management"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"assigned_to", "key_number", "key_type", "vehicle_id"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("vehicle_id", "")) > 50:
            raise ValidationError("vehicle_id too long (max 50)")
        if len(data.get("key_type", "")) > 50:
            raise ValidationError("key_type too long (max 50)")
        if len(data.get("key_number", "")) > 50:
            raise ValidationError("key_number too long (max 50)")
        if len(data.get("assigned_to", "")) > 100:
            raise ValidationError("assigned_to too long (max 100)")
        if len(data.get("spare_key_location", "")) > 200:
            raise ValidationError("spare_key_location too long (max 200)")
        if len(data.get("transponder_id", "")) > 50:
            raise ValidationError("transponder_id too long (max 50)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        return {
            "assigned_to",
            "issued_date",
            "key_condition",
            "key_number",
            "key_type",
            "last_programmed_date",
            "notes",
            "replacement_cost",
            "returned_date",
            "spare_key_location",
            "tags",
            "transponder_id",
            "vehicle_id",
        }

    def return_key(self, key_id: str, condition: str) -> dict:
        valid_conditions = {"good", "worn", "damaged", "lost"}
        if condition not in valid_conditions:
            raise ValidationError(f"Invalid condition: {condition}")
        with self._guarded_write("return_key", key_id) as items:
            item = next((i for i in items if i["id"] == key_id), None)
            if not item:
                raise NotFoundError(f"FleetKeyManagementManager item {key_id} not found")
            item["returned_date"] = current_timestamp()
            item["key_condition"] = condition
            item["updated_at"] = current_timestamp()
        self._audit("return_key", key_id, {"condition": condition})
        return item

    def get_keys_by_vehicle(self, vehicle_id: str) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if i.get("vehicle_id") == vehicle_id]

    def get_unreturned_keys(self) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if not i.get("returned_date")]

    def get_lost_keys(self) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if i.get("key_condition") == "lost"]

    def calculate_replacement_costs(self) -> float:
        items = self.list_unbound()
        lost = [i for i in items if i.get("key_condition") in {"lost", "damaged"}]
        return sum(i.get("replacement_cost", 0) for i in lost if isinstance(i.get("replacement_cost"), (int, float)))
