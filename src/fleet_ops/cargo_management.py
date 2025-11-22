"""Manager for cargo items operations."""

from .base_manager import BaseManager
from .constants import CARGO_CLASSIFICATIONS
from .exceptions import NotFoundError, ValidationError


class CargoManagementManager(BaseManager):
    """Manage cargo items."""

    COLLECTION_NAME = "cargo_items"

    def _validate_data(self, data: dict) -> None:
        """Validate input data before creation."""
        required = {
            "cargo_id_code",
            "classification",
            "description",
            "weight_kg",
        }
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("cargo_id_code", "")) > 100:
            raise ValidationError("cargo_id_code too long (max 100)")
        if len(data.get("description", "")) > 500:
            raise ValidationError("description too long (max 500)")
        if len(data.get("classification", "")) > 50:
            raise ValidationError("classification too long (max 50)")
        if len(data.get("hazmat_class", "")) > 50:
            raise ValidationError("hazmat_class too long (max 50)")
        if len(data.get("handling_instructions", "")) > 500:
            raise ValidationError("handling_instructions too long (max 500)")
        if len(data.get("origin_country", "")) > 100:
            raise ValidationError("origin_country too long (max 100)")
        if len(data.get("destination_country", "")) > 100:
            raise ValidationError("destination_country too long (max 100)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        """Return fields allowed in update()."""
        return {
            "cargo_id_code",
            "classification",
            "declared_value",
            "description",
            "destination_country",
            "handling_instructions",
            "hazmat_class",
            "notes",
            "origin_country",
            "tags",
            "temperature_max",
            "temperature_min",
            "volume_m3",
            "weight_kg",
        }

    def classify_cargo(self, cargo_item_id: str, classification: str) -> dict:
        """Classify or reclassify a cargo item."""
        if classification not in CARGO_CLASSIFICATIONS:
            raise ValidationError(f"Invalid classification: {classification}. Valid: {CARGO_CLASSIFICATIONS}")
        from .utils import current_timestamp

        with self._guarded_write("classify_cargo", cargo_item_id) as items:
            cargo = next((c for c in items if c["id"] == cargo_item_id), None)
            if not cargo:
                raise NotFoundError(f"Cargo {cargo_item_id} not found")
            cargo["classification"] = classification
            cargo["updated_at"] = current_timestamp()
        self._audit(
            "classify_cargo",
            cargo_item_id,
            {"classification": classification},
        )
        return cargo

    def get_by_classification(self, classification: str) -> list[dict]:
        """Get records by classification."""
        items = self.list_unbound()
        return [i for i in items if i.get("classification") == classification]

    def get_hazardous(self) -> list[dict]:
        """Get all hazardous cargo items."""
        items = self.list_unbound()
        return [c for c in items if c.get("classification") == "hazardous"]
