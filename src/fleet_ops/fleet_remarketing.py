"""Fleet domain module: FleetRemarketingManager."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetRemarketingManager(BaseManager):
    """Manager for fleet remarketing operations."""

    COLLECTION_NAME = "fleet_remarketing"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"asset_id", "channel", "condition", "listing_price"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("asset_id", "")) > 50:
            raise ValidationError("asset_id too long (max 50)")
        if len(data.get("channel", "")) > 100:
            raise ValidationError("channel too long (max 100)")
        if len(data.get("description", "")) > 1000:
            raise ValidationError("description too long (max 1000)")
        if len(data.get("buyer_name", "")) > 200:
            raise ValidationError("buyer_name too long (max 200)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        return {
            "asset_id",
            "buyer_name",
            "channel",
            "condition",
            "description",
            "listing_date",
            "listing_price",
            "mileage_at_listing",
            "notes",
            "photos_count",
            "reserve_price",
            "sale_price",
            "tags",
        }

    def finalize_sale(self, listing_id: str, buyer_name: str, sale_price: float) -> dict:
        if sale_price <= 0:
            raise ValidationError("Sale price must be positive")
        with self._guarded_write("finalize_sale", listing_id) as items:
            item = next((i for i in items if i["id"] == listing_id), None)
            if not item:
                raise NotFoundError(f"FleetRemarketingManager item {listing_id} not found")
            item["buyer_name"] = buyer_name
            item["sale_price"] = sale_price
            item["sold_at"] = current_timestamp()
            item["updated_at"] = current_timestamp()
        self._audit("finalize_sale", listing_id, {"buyer_name": buyer_name, "sale_price": sale_price})
        return item

    def get_listings_by_channel(self, channel: str) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if i.get("channel") == channel]

    def get_unsold_listings(self) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if not i.get("buyer_name")]

    def calculate_average_listing_price(self) -> float:
        items = self.list_unbound()
        prices = [i["listing_price"] for i in items if isinstance(i.get("listing_price"), (int, float))]
        if not prices:
            return 0.0
        return sum(prices) / len(prices)

    def get_sold_items(self) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if i.get("buyer_name") and i.get("sale_price")]
