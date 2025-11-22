"""Manager for fleet assets operations."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError


class FleetInventoryManager(BaseManager):
    """Manage fleet assets."""

    COLLECTION_NAME = "fleet_assets"

    def _validate_data(self, data: dict) -> None:
        """Validate input data before creation."""
        required = {
            "acquisition_date",
            "asset_tag",
            "asset_type",
            "description",
        }
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("asset_tag", "")) > 50:
            raise ValidationError("asset_tag too long (max 50)")
        if len(data.get("asset_type", "")) > 100:
            raise ValidationError("asset_type too long (max 100)")
        if len(data.get("description", "")) > 500:
            raise ValidationError("description too long (max 500)")
        if len(data.get("location", "")) > 200:
            raise ValidationError("location too long (max 200)")
        if len(data.get("condition", "")) > 50:
            raise ValidationError("condition too long (max 50)")
        if len(data.get("serial_number", "")) > 100:
            raise ValidationError("serial_number too long (max 100)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        """Return fields allowed in update()."""
        return {
            "acquisition_cost",
            "acquisition_date",
            "asset_tag",
            "asset_type",
            "assigned_to",
            "condition",
            "current_value",
            "description",
            "location",
            "notes",
            "serial_number",
            "tags",
            "warranty_expiry",
        }

    def assign_asset(self, asset_id: str, assignee: str) -> dict:
        """Assign an asset to a person or department."""
        from .utils import current_timestamp

        with self._guarded_write("assign_asset", asset_id) as items:
            asset = next((a for a in items if a["id"] == asset_id), None)
            if not asset:
                raise NotFoundError(f"Asset {asset_id} not found")
            asset["assigned_to"] = assignee
            asset["updated_at"] = current_timestamp()
        self._audit("assign_asset", asset_id, {"assignee": assignee})
        return asset

    def get_by_type(self, asset_type: str) -> list[dict]:
        """Get records by asset_type."""
        items = self.list_unbound()
        return [i for i in items if i.get("asset_type") == asset_type]

    def depreciate(self, asset_id: str, depreciation_rate: float) -> dict:
        """Apply depreciation to an asset."""
        if depreciation_rate < 0 or depreciation_rate > 1:
            raise ValidationError("Depreciation rate must be between 0 and 1")
        from .utils import current_timestamp

        with self._guarded_write("depreciate", asset_id) as items:
            asset = next((a for a in items if a["id"] == asset_id), None)
            if not asset:
                raise NotFoundError(f"Asset {asset_id} not found")
            current_val = asset.get("current_value", 0)
            asset["current_value"] = current_val * (1 - depreciation_rate)
            asset["updated_at"] = current_timestamp()
        self._audit(
            "depreciate",
            asset_id,
            {"depreciation_rate": depreciation_rate},
        )
        return asset
