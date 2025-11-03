"""Fleet domain module: FleetClientPortalManager."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetClientPortalManager(BaseManager):
    """Manager for fleet client portal operations."""

    COLLECTION_NAME = "fleet_client_portal"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"client_id", "company_name", "contact_email", "plan_type"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("client_id", "")) > 50:
            raise ValidationError("client_id too long (max 50)")
        if len(data.get("company_name", "")) > 200:
            raise ValidationError("company_name too long (max 200)")
        if len(data.get("contact_email", "")) > 254:
            raise ValidationError("contact_email too long (max 254)")
        if len(data.get("plan_type", "")) > 50:
            raise ValidationError("plan_type too long (max 50)")
        if len(data.get("webhook_url", "")) > 500:
            raise ValidationError("webhook_url too long (max 500)")
        if len(data.get("billing_address", "")) > 500:
            raise ValidationError("billing_address too long (max 500)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        return {
            "api_quota",
            "api_usage",
            "billing_address",
            "client_id",
            "company_name",
            "contact_email",
            "last_login",
            "notes",
            "notification_prefs",
            "plan_type",
            "portal_enabled",
            "shipments_this_month",
            "tags",
            "webhook_url",
        }

    def toggle_portal_access(self, portal_id: str, enabled: bool) -> dict:
        if not isinstance(enabled, bool):
            raise ValidationError("Enabled must be a boolean")
        with self._guarded_write("toggle_portal_access", portal_id) as items:
            item = next((i for i in items if i["id"] == portal_id), None)
            if not item:
                raise NotFoundError(f"FleetClientPortalManager item {portal_id} not found")
            item["portal_enabled"] = enabled
            item["access_changed_at"] = current_timestamp()
            item["updated_at"] = current_timestamp()
        self._audit("toggle_portal_access", portal_id, {"enabled": enabled})
        return item

    def get_active_portals(self) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if i.get("portal_enabled")]

    def get_clients_by_plan(self, plan_type: str) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if i.get("plan_type") == plan_type]

    def get_high_usage_clients(self, threshold_pct: float = 80.0) -> list[dict]:
        items = self.list_unbound()
        return [
            i
            for i in items
            if isinstance(i.get("api_usage"), (int, float))
            and isinstance(i.get("api_quota"), (int, float))
            and i["api_quota"] > 0
            and (i["api_usage"] / i["api_quota"]) * 100 >= threshold_pct
        ]

    def calculate_total_shipments(self) -> int:
        items = self.list_unbound()
        return sum(
            i.get("shipments_this_month", 0) for i in items if isinstance(i.get("shipments_this_month"), (int, float))
        )
