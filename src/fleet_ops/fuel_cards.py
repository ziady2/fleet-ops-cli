"""Manager for fuel cards operations."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError


class FuelCardsManager(BaseManager):
    """Manage fuel cards."""

    COLLECTION_NAME = "fuel_cards"

    def _validate_data(self, data: dict) -> None:
        """Validate input data before creation."""
        required = {"card_number", "driver_id", "provider", "vehicle_id"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("card_number", "")) > 50:
            raise ValidationError("card_number too long (max 50)")
        if len(data.get("provider", "")) > 200:
            raise ValidationError("provider too long (max 200)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        """Return fields allowed in update()."""
        return {
            "card_number",
            "card_status",
            "daily_limit",
            "driver_id",
            "expiry_date",
            "last_used_date",
            "monthly_limit",
            "notes",
            "pin_set",
            "provider",
            "tags",
            "total_spent",
            "vehicle_id",
        }

    def activate_card(self, card_id: str) -> dict:
        """Activate a fuel card."""
        from .utils import current_timestamp

        with self._guarded_write("activate_card", card_id) as items:
            card = next((c for c in items if c["id"] == card_id), None)
            if not card:
                raise NotFoundError(f"Card {card_id} not found")
            card["card_status"] = "active"
            card["updated_at"] = current_timestamp()
        self._audit("activate_card", card_id, {})
        return card

    def deactivate_card(self, card_id: str) -> dict:
        """Deactivate a fuel card."""
        from .utils import current_timestamp

        with self._guarded_write("deactivate_card", card_id) as items:
            card = next((c for c in items if c["id"] == card_id), None)
            if not card:
                raise NotFoundError(f"Card {card_id} not found")
            card["card_status"] = "inactive"
            card["updated_at"] = current_timestamp()
        self._audit("deactivate_card", card_id, {})
        return card

    def get_by_driver(self, driver_id: str) -> list[dict]:
        """Get records by driver_id."""
        items = self.list_unbound()
        return [i for i in items if i.get("driver_id") == driver_id]
