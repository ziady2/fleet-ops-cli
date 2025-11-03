"""Fleet domain module: FleetBrandingManagementManager."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetBrandingManagementManager(BaseManager):
    """Manager for fleet branding operations."""

    COLLECTION_NAME = "fleet_branding"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"applied_date", "branding_type", "design_name", "vehicle_id"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("vehicle_id", "")) > 50:
            raise ValidationError("vehicle_id too long (max 50)")
        if len(data.get("branding_type", "")) > 50:
            raise ValidationError("branding_type too long (max 50)")
        if len(data.get("design_name", "")) > 200:
            raise ValidationError("design_name too long (max 200)")
        if len(data.get("vendor_name", "")) > 200:
            raise ValidationError("vendor_name too long (max 200)")
        if len(data.get("material_type", "")) > 100:
            raise ValidationError("material_type too long (max 100)")
        if len(data.get("campaign_name", "")) > 200:
            raise ValidationError("campaign_name too long (max 200)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        return {
            "applied_date",
            "branding_type",
            "campaign_name",
            "condition",
            "cost",
            "coverage_area_sqm",
            "design_name",
            "material_type",
            "next_inspection_date",
            "notes",
            "removal_date",
            "tags",
            "vehicle_id",
            "vendor_name",
        }

    def schedule_removal(self, branding_id: str, removal_date: str) -> dict:
        if len(removal_date) > 30:
            raise ValidationError("Removal date too long (max 30)")
        with self._guarded_write("schedule_removal", branding_id) as items:
            item = next((i for i in items if i["id"] == branding_id), None)
            if not item:
                raise NotFoundError(f"FleetBrandingManagementManager item {branding_id} not found")
            item["removal_date"] = removal_date
            item["removal_scheduled_at"] = current_timestamp()
            item["updated_at"] = current_timestamp()
        self._audit("schedule_removal", branding_id, {"removal_date": removal_date})
        return item

    def get_brandings_by_vehicle(self, vehicle_id: str) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if i.get("vehicle_id") == vehicle_id]

    def get_active_brandings(self) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if not i.get("removal_date")]

    def get_brandings_by_campaign(self, campaign_name: str) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if i.get("campaign_name") == campaign_name]

    def calculate_total_branding_cost(self) -> float:
        items = self.list_unbound()
        return sum(i.get("cost", 0) for i in items if isinstance(i.get("cost"), (int, float)))
