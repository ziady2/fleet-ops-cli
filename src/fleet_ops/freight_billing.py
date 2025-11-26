"""Manager for freight invoices operations."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError


class FreightBillingManager(BaseManager):
    """Manage freight invoices."""

    COLLECTION_NAME = "freight_invoices"

    def _validate_data(self, data: dict) -> None:
        """Validate input data before creation."""
        required = {"amount", "billing_date", "customer_id", "invoice_number"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("invoice_number", "")) > 100:
            raise ValidationError("invoice_number too long (max 100)")
        if len(data.get("customer_id", "")) > 100:
            raise ValidationError("customer_id too long (max 100)")
        if len(data.get("currency", "")) > 10:
            raise ValidationError("currency too long (max 10)")
        if len(data.get("payment_method", "")) > 50:
            raise ValidationError("payment_method too long (max 50)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set:
        """Return fields allowed in update()."""
        return {
            "amount",
            "billing_date",
            "currency",
            "customer_id",
            "discount",
            "due_date",
            "invoice_number",
            "notes",
            "payment_method",
            "payment_status",
            "shipment_id",
            "tags",
            "tax_amount",
        }

    def mark_paid(self, invoice_id: str, payment_method: str) -> dict:
        """Mark an invoice as paid."""
        from .utils import current_timestamp

        with self._guarded_write("mark_paid", invoice_id) as items:
            invoice = next((i for i in items if i["id"] == invoice_id), None)
            if not invoice:
                raise NotFoundError(f"Invoice {invoice_id} not found")
            invoice["payment_status"] = "paid"
            invoice["payment_method"] = payment_method
            invoice["paid_at"] = current_timestamp()
            invoice["updated_at"] = current_timestamp()
        self._audit(
            "mark_paid",
            invoice_id,
            {"payment_method": payment_method},
        )
        return invoice

    def get_by_customer(self, customer_id: str) -> list:
        """Get records by customer_id."""
        items = self.list_unbound()
        return [i for i in items if i.get("customer_id") == customer_id]

    def get_overdue_invoices(self) -> list:
        """Get all overdue invoices."""
        from .utils import current_timestamp

        now = current_timestamp()
        items = self.list_unbound()
        return [
            i
            for i in items
            if i.get("due_date", "") < now
            and i.get("payment_status") != "paid"
        ]

