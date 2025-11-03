"""Fleet domain module: FleetVendorNegotiationManager."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetVendorNegotiationManager(BaseManager):
    """Manager for fleet vendor negotiation operations."""

    COLLECTION_NAME = "fleet_vendor_negotiation"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"contract_type", "initial_offer", "vendor_id", "vendor_name"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("vendor_id", "")) > 50:
            raise ValidationError("vendor_id too long (max 50)")
        if len(data.get("vendor_name", "")) > 200:
            raise ValidationError("vendor_name too long (max 200)")
        if len(data.get("contract_type", "")) > 100:
            raise ValidationError("contract_type too long (max 100)")
        if len(data.get("negotiator", "")) > 100:
            raise ValidationError("negotiator too long (max 100)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        return {
            "agreed_price",
            "contract_type",
            "counter_offer",
            "discount_pct",
            "end_date",
            "initial_offer",
            "negotiator",
            "notes",
            "payment_terms_days",
            "rounds_count",
            "start_date",
            "tags",
            "vendor_id",
            "vendor_name",
            "volume_commitment",
        }

    def close_negotiation(self, negotiation_id: str, agreed_price: float, discount_pct: float) -> dict:
        if agreed_price <= 0:
            raise ValidationError("Agreed price must be positive")
        if discount_pct < 0 or discount_pct > 100:
            raise ValidationError("Discount must be 0-100")
        with self._guarded_write("close_negotiation", negotiation_id) as items:
            item = next((i for i in items if i["id"] == negotiation_id), None)
            if not item:
                raise NotFoundError(f"FleetVendorNegotiationManager item {negotiation_id} not found")
            item["agreed_price"] = agreed_price
            item["discount_pct"] = discount_pct
            item["closed_at"] = current_timestamp()
            item["updated_at"] = current_timestamp()
        self._audit("close_negotiation", negotiation_id, {"agreed_price": agreed_price, "discount_pct": discount_pct})
        return item

    def get_negotiations_by_vendor(self, vendor_id: str) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if i.get("vendor_id") == vendor_id]

    def get_open_negotiations(self) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if not i.get("closed_at")]

    def calculate_avg_discount(self) -> float:
        items = self.list_unbound()
        discounts = [
            i["discount_pct"] for i in items if isinstance(i.get("discount_pct"), (int, float)) and i.get("closed_at")
        ]
        if not discounts:
            return 0.0
        return sum(discounts) / len(discounts)

    def calculate_total_savings(self) -> float:
        items = self.list_unbound()
        savings = 0.0
        for i in items:
            initial = i.get("initial_offer", 0)
            agreed = i.get("agreed_price", 0)
            if isinstance(initial, (int, float)) and isinstance(agreed, (int, float)) and i.get("closed_at"):
                savings += max(0, initial - agreed)
        return savings
