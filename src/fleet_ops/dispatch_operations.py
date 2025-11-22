"""Manager for dispatch orders operations."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError


class DispatchOperationsManager(BaseManager):
    """Manage dispatch orders."""

    COLLECTION_NAME = "dispatch_orders"

    def _validate_data(self, data: dict) -> None:
        """Validate input data before creation."""
        required = {"destination", "driver_id", "order_number", "vehicle_id"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("order_number", "")) > 100:
            raise ValidationError("order_number too long (max 100)")
        if len(data.get("destination", "")) > 200:
            raise ValidationError("destination too long (max 200)")
        if len(data.get("origin", "")) > 200:
            raise ValidationError("origin too long (max 200)")
        if len(data.get("cargo_description", "")) > 500:
            raise ValidationError("cargo_description too long (max 500)")
        if len(data.get("contact_phone", "")) > 20:
            raise ValidationError("contact_phone too long (max 20)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        """Return fields allowed in update()."""
        return {
            "cargo_description",
            "contact_phone",
            "customer_id",
            "destination",
            "dispatch_time",
            "driver_id",
            "estimated_arrival",
            "notes",
            "order_number",
            "origin",
            "priority",
            "tags",
            "vehicle_id",
        }

    def assign_to_driver(self, order_id: str, driver_id: str) -> dict:
        """Assign a dispatch order to a driver."""
        from .utils import current_timestamp

        with self._guarded_write("assign_to_driver", order_id) as items:
            order = next((o for o in items if o["id"] == order_id), None)
            if not order:
                raise NotFoundError(f"Order {order_id} not found")
            order["driver_id"] = driver_id
            order["updated_at"] = current_timestamp()
        self._audit(
            "assign_to_driver",
            order_id,
            {"driver_id": driver_id},
        )
        return order

    def get_by_driver(self, driver_id: str) -> list[dict]:
        """Get records by driver_id."""
        items = self.list_unbound()
        return [i for i in items if i.get("driver_id") == driver_id]

    def get_active_dispatches(self) -> list[dict]:
        """Get all active dispatch orders."""
        items = self.list_unbound()
        return [o for o in items if o.get("delivered_at") is None]

    def mark_delivered(self, order_id: str, delivery_notes: str = "") -> dict:
        """Mark a dispatch order as delivered."""
        from .utils import current_timestamp

        with self._guarded_write("mark_delivered", order_id) as items:
            order = next((o for o in items if o["id"] == order_id), None)
            if not order:
                raise NotFoundError(f"Order {order_id} not found")
            order["delivered_at"] = current_timestamp()
            order["delivery_notes"] = delivery_notes
            order["updated_at"] = current_timestamp()
        self._audit(
            "mark_delivered",
            order_id,
            {"delivery_notes": delivery_notes},
        )
        return order
