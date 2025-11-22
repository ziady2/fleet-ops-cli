"""Manager for deliveries operations."""

from .base_manager import BaseManager
from .constants import DELIVERY_STATUSES
from .exceptions import NotFoundError, ValidationError


class DeliveryTrackingManager(BaseManager):
    """Manage deliveries."""

    COLLECTION_NAME = "deliveries"

    def _validate_data(self, data: dict) -> None:
        """Validate input data before creation."""
        required = {
            "destination",
            "recipient",
            "tracking_number",
            "vehicle_id",
        }
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("tracking_number", "")) > 100:
            raise ValidationError("tracking_number too long (max 100)")
        if len(data.get("recipient", "")) > 200:
            raise ValidationError("recipient too long (max 200)")
        if len(data.get("destination", "")) > 300:
            raise ValidationError("destination too long (max 300)")
        if len(data.get("signature", "")) > 200:
            raise ValidationError("signature too long (max 200)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        """Return fields allowed in update()."""
        return {
            "actual_delivery",
            "delivery_status",
            "destination",
            "driver_id",
            "estimated_delivery",
            "notes",
            "package_count",
            "recipient",
            "signature",
            "tags",
            "tracking_number",
            "vehicle_id",
            "weight_kg",
        }

    def update_delivery_status(self, delivery_id: str, new_status: str) -> dict:
        """Update the delivery status."""
        if new_status not in DELIVERY_STATUSES:
            raise ValidationError(f"Invalid delivery status: {new_status}")
        from .utils import current_timestamp

        with self._guarded_write("update_delivery_status", delivery_id) as items:
            delivery = next((d for d in items if d["id"] == delivery_id), None)
            if not delivery:
                raise NotFoundError(f"Delivery {delivery_id} not found")
            delivery["delivery_status"] = new_status
            delivery["updated_at"] = current_timestamp()
        self._audit(
            "update_delivery_status",
            delivery_id,
            {"new_status": new_status},
        )
        return delivery

    def get_by_tracking(self, tracking_number: str) -> list[dict]:
        """Get records by tracking_number."""
        items = self.list_unbound()
        return [i for i in items if i.get("tracking_number") == tracking_number]

    def get_by_driver(self, driver_id: str) -> list[dict]:
        """Get records by driver_id."""
        items = self.list_unbound()
        return [i for i in items if i.get("driver_id") == driver_id]

    def confirm_delivery(self, delivery_id: str, signature: str) -> dict:
        """Confirm delivery with a signature."""
        from .utils import current_timestamp

        with self._guarded_write("confirm_delivery", delivery_id) as items:
            delivery = next((d for d in items if d["id"] == delivery_id), None)
            if not delivery:
                raise NotFoundError(f"Delivery {delivery_id} not found")
            delivery["signature"] = signature
            delivery["actual_delivery"] = current_timestamp()
            delivery["delivery_status"] = "delivered"
            delivery["updated_at"] = current_timestamp()
        self._audit(
            "confirm_delivery",
            delivery_id,
            {"signature": signature},
        )
        return delivery
