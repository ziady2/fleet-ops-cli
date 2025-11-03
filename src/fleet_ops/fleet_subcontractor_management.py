"""Fleet domain module: FleetSubcontractorManagementManager."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetSubcontractorManagementManager(BaseManager):
    """Manager for fleet subcontractors operations."""

    COLLECTION_NAME = "fleet_subcontractors"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"company_name", "contact_person", "hourly_rate", "service_type"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("company_name", "")) > 200:
            raise ValidationError("company_name too long (max 200)")
        if len(data.get("contact_person", "")) > 100:
            raise ValidationError("contact_person too long (max 100)")
        if len(data.get("service_type", "")) > 100:
            raise ValidationError("service_type too long (max 100)")
        if len(data.get("license_number", "")) > 50:
            raise ValidationError("license_number too long (max 50)")
        if len(data.get("region", "")) > 100:
            raise ValidationError("region too long (max 100)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        return {
            "company_name",
            "completed_jobs",
            "contact_person",
            "contract_end",
            "contract_start",
            "hourly_rate",
            "insurance_verified",
            "license_number",
            "notes",
            "rating",
            "region",
            "service_type",
            "tags",
            "total_billed",
        }

    def update_rating(self, subcontractor_id: str, new_rating: float) -> dict:
        if new_rating < 0 or new_rating > 5:
            raise ValidationError("Rating must be between 0 and 5")
        with self._guarded_write("update_rating", subcontractor_id) as items:
            item = next((i for i in items if i["id"] == subcontractor_id), None)
            if not item:
                raise NotFoundError(f"FleetSubcontractorManagementManager item {subcontractor_id} not found")
            item["rating"] = new_rating
            item["rating_updated_at"] = current_timestamp()
            item["updated_at"] = current_timestamp()
        self._audit("update_rating", subcontractor_id, {"new_rating": new_rating})
        return item

    def get_top_rated_subcontractors(self, min_rating: float = 4.0) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if isinstance(i.get("rating"), (int, float)) and i["rating"] >= min_rating]

    def get_subcontractors_by_service(self, service_type: str) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if i.get("service_type") == service_type]

    def calculate_total_billed(self) -> float:
        items = self.list_unbound()
        return sum(i.get("total_billed", 0) for i in items if isinstance(i.get("total_billed"), (int, float)))

    def get_unverified_insurance(self) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if not i.get("insurance_verified")]
