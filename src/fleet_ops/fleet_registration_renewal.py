"""Fleet domain module: FleetRegistrationRenewalManager."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetRegistrationRenewalManager(BaseManager):
    """Manager for fleet registration renewal operations."""

    COLLECTION_NAME = "fleet_registration_renewal"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"expiry_date", "jurisdiction", "registration_number", "vehicle_id"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("vehicle_id", "")) > 50:
            raise ValidationError("vehicle_id too long (max 50)")
        if len(data.get("registration_number", "")) > 50:
            raise ValidationError("registration_number too long (max 50)")
        if len(data.get("jurisdiction", "")) > 100:
            raise ValidationError("jurisdiction too long (max 100)")
        if len(data.get("expiry_date", "")) > 30:
            raise ValidationError("expiry_date too long (max 30)")
        if len(data.get("plate_type", "")) > 50:
            raise ValidationError("plate_type too long (max 50)")
        if len(data.get("renewed_by", "")) > 100:
            raise ValidationError("renewed_by too long (max 100)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        return {
            "currency",
            "emissions_test_passed",
            "expiry_date",
            "fee_amount",
            "insurance_verified",
            "jurisdiction",
            "notes",
            "plate_type",
            "registration_number",
            "renewal_date",
            "renewed_by",
            "smog_check_date",
            "tags",
            "vehicle_id",
        }

    def process_renewal(self, renewal_id: str, fee_amount: float, new_expiry: str) -> dict:
        if fee_amount < 0:
            raise ValidationError("Fee cannot be negative")
        if len(new_expiry) > 30:
            raise ValidationError("New expiry date too long (max 30)")
        with self._guarded_write("process_renewal", renewal_id) as items:
            item = next((i for i in items if i["id"] == renewal_id), None)
            if not item:
                raise NotFoundError(f"FleetRegistrationRenewalManager item {renewal_id} not found")
            item["fee_amount"] = fee_amount
            item["expiry_date"] = new_expiry
            item["renewal_date"] = current_timestamp()
            item["updated_at"] = current_timestamp()
        self._audit("process_renewal", renewal_id, {"fee_amount": fee_amount, "new_expiry": new_expiry})
        return item

    def get_renewals_by_vehicle(self, vehicle_id: str) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if i.get("vehicle_id") == vehicle_id]

    def get_pending_renewals(self) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if not i.get("renewal_date")]

    def calculate_total_fees(self) -> float:
        items = self.list_unbound()
        return sum(i.get("fee_amount", 0) for i in items if isinstance(i.get("fee_amount"), (int, float)))

    def get_renewals_by_jurisdiction(self, jurisdiction: str) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if i.get("jurisdiction") == jurisdiction]
