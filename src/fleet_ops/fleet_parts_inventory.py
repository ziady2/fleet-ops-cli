"""Fleet domain module: FleetPartsInventoryManager."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetPartsInventoryManager(BaseManager):
    """Manager for fleet parts inventory operations."""

    COLLECTION_NAME = "fleet_parts_inventory"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"category", "part_name", "part_number", "quantity_on_hand"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("part_number", "")) > 50:
            raise ValidationError("part_number too long (max 50)")
        if len(data.get("part_name", "")) > 200:
            raise ValidationError("part_name too long (max 200)")
        if len(data.get("category", "")) > 100:
            raise ValidationError("category too long (max 100)")
        if len(data.get("warehouse_location", "")) > 100:
            raise ValidationError("warehouse_location too long (max 100)")
        if len(data.get("supplier_id", "")) > 50:
            raise ValidationError("supplier_id too long (max 50)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        return {
            "category",
            "compatible_vehicles",
            "last_ordered_date",
            "lead_time_days",
            "notes",
            "part_name",
            "part_number",
            "quantity_on_hand",
            "reorder_point",
            "supplier_id",
            "tags",
            "unit_cost",
            "warehouse_location",
        }

    def adjust_stock(self, part_id: str, quantity_change: int, reason: str) -> dict:
        if len(reason) > 500:
            raise ValidationError("Reason too long (max 500)")
        with self._guarded_write("adjust_stock", part_id) as items:
            item = next((i for i in items if i["id"] == part_id), None)
            if not item:
                raise NotFoundError(f"FleetPartsInventoryManager item {part_id} not found")
            current_qty = item.get("quantity_on_hand", 0)
            new_qty = current_qty + quantity_change
            if new_qty < 0:
                raise ValidationError("Stock cannot go negative")
            item["quantity_on_hand"] = new_qty
            item["last_adjustment_at"] = current_timestamp()
            item["updated_at"] = current_timestamp()
        self._audit("adjust_stock", part_id, {"quantity_change": quantity_change, "reason": reason})
        return item

    def get_low_stock_parts(self) -> list[dict]:
        items = self.list_unbound()
        return [
            i
            for i in items
            if isinstance(i.get("quantity_on_hand"), (int, float))
            and isinstance(i.get("reorder_point"), (int, float))
            and i["quantity_on_hand"] <= i["reorder_point"]
        ]

    def get_parts_by_category(self, category: str) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if i.get("category") == category]

    def calculate_total_inventory_value(self) -> float:
        items = self.list_unbound()
        total = 0.0
        for item in items:
            qty = item.get("quantity_on_hand", 0)
            cost = item.get("unit_cost", 0)
            if isinstance(qty, (int, float)) and isinstance(cost, (int, float)):
                total += qty * cost
        return total

    def get_parts_by_supplier(self, supplier_id: str) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if i.get("supplier_id") == supplier_id]
