"""Manager for warehouse items operations."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError


class WarehouseOperationsManager(BaseManager):
    """Manage warehouse items."""

    COLLECTION_NAME = "warehouse_items"

    def _validate_data(self, data: dict) -> None:
        """Validate input data before creation."""
        required = {"item_code", "item_name", "quantity", "warehouse_id"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("item_code", "")) > 50:
            raise ValidationError("item_code too long (max 50)")
        if len(data.get("item_name", "")) > 200:
            raise ValidationError("item_name too long (max 200)")
        if len(data.get("warehouse_id", "")) > 100:
            raise ValidationError("warehouse_id too long (max 100)")
        if len(data.get("location_bin", "")) > 50:
            raise ValidationError("location_bin too long (max 50)")
        if len(data.get("category", "")) > 100:
            raise ValidationError("category too long (max 100)")
        if len(data.get("supplier", "")) > 200:
            raise ValidationError("supplier too long (max 200)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set:
        """Return fields allowed in update()."""
        return {
            "category",
            "item_code",
            "item_name",
            "location_bin",
            "max_stock",
            "notes",
            "quantity",
            "reorder_level",
            "supplier",
            "tags",
            "unit_price",
            "unit_weight",
            "warehouse_id",
        }

    def adjust_quantity(self, item_id: str, adjustment: int) -> dict:
        """Adjust warehouse item quantity."""
        from .utils import current_timestamp

        with self._guarded_write("adjust_quantity", item_id) as items:
            item = next((i for i in items if i["id"] == item_id), None)
            if not item:
                raise NotFoundError(f"Item {item_id} not found")
            item["quantity"] = item.get("quantity", 0) + adjustment
            if item["quantity"] < 0:
                raise ValidationError("Quantity cannot be negative")
            item["updated_at"] = current_timestamp()
        self._audit(
            "adjust_quantity",
            item_id,
            {"adjustment": adjustment},
        )
        return item

    def get_by_warehouse(self, warehouse_id: str) -> list:
        """Get records by warehouse_id."""
        items = self.list_unbound()
        return [i for i in items if i.get("warehouse_id") == warehouse_id]

    def get_low_stock(self) -> list:
        """Get items below reorder level."""
        items = self.list_unbound()
        return [
            i
            for i in items
            if i.get("quantity", 0) <= i.get("reorder_level", 0)
        ]

