"""Fleet domain module: FleetContractBillingManager."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetContractBillingManager(BaseManager):
    """Manager for fleet contract billing operations."""

    COLLECTION_NAME = "fleet_contract_billing"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"billing_period", "client_name", "contract_id", "total_amount"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("contract_id", "")) > 50:
            raise ValidationError("contract_id too long (max 50)")
        if len(data.get("client_name", "")) > 200:
            raise ValidationError("client_name too long (max 200)")
        if len(data.get("billing_period", "")) > 50:
            raise ValidationError("billing_period too long (max 50)")
        if len(data.get("currency", "")) > 10:
            raise ValidationError("currency too long (max 10)")
        if len(data.get("payment_method", "")) > 50:
            raise ValidationError("payment_method too long (max 50)")
        if len(data.get("invoice_number", "")) > 50:
            raise ValidationError("invoice_number too long (max 50)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        return {
            "billing_period",
            "client_name",
            "contract_id",
            "currency",
            "discount_pct",
            "due_date",
            "invoice_number",
            "line_items_count",
            "notes",
            "paid_date",
            "payment_method",
            "tags",
            "tax_amount",
            "total_amount",
        }

    def mark_paid(self, billing_id: str, payment_method: str) -> dict:
        if len(payment_method) > 50:
            raise ValidationError("Payment method too long (max 50)")
        with self._guarded_write("mark_paid", billing_id) as items:
            item = next((i for i in items if i["id"] == billing_id), None)
            if not item:
                raise NotFoundError(f"FleetContractBillingManager item {billing_id} not found")
            item["paid_date"] = current_timestamp()
            item["payment_method"] = payment_method
            item["updated_at"] = current_timestamp()
        self._audit("mark_paid", billing_id, {"payment_method": payment_method})
        return item

    def get_unpaid_invoices(self) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if not i.get("paid_date")]

    def get_invoices_by_client(self, client_name: str) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if i.get("client_name") == client_name]

    def calculate_total_revenue(self) -> float:
        items = self.list_unbound()
        return sum(
            i["total_amount"] for i in items if isinstance(i.get("total_amount"), (int, float)) and i.get("paid_date")
        )

    def calculate_outstanding_balance(self) -> float:
        items = self.list_unbound()
        return sum(
            i["total_amount"]
            for i in items
            if isinstance(i.get("total_amount"), (int, float)) and not i.get("paid_date")
        )
