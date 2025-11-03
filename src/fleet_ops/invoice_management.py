"""Fleet operations invoice management module."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .validators import sanitize_text


class InvoiceManager(BaseManager):
    """Manager for invoices operations."""

    COLLECTION_NAME = "invoices"

    def _validate_data(self, data: dict) -> None:
        """Validate required fields and string lengths."""
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"currency", "customer_id", "invoice_number", "line_items"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("invoice_number", "")) > 50:
            raise ValidationError("invoice_number too long (max 50)")
        if len(data.get("currency", "")) > 10:
            raise ValidationError("currency too long (max 10)")
        if len(data.get("po_number", "")) > 100:
            raise ValidationError("po_number too long (max 100)")
        if len(data.get("notes", "")) > 1000:
            raise ValidationError("notes too long (max 1000)")

    def _allowed_fields(self) -> set[str]:
        """Fields allowed in update operations."""
        return {
            "amount_paid",
            "billing_address",
            "currency",
            "customer_id",
            "discount_percent",
            "due_date",
            "invoice_number",
            "line_items",
            "notes",
            "payment_method",
            "payment_terms_days",
            "po_number",
            "subtotal",
            "tags",
            "tax_amount",
            "tax_rate",
            "total",
        }

    def calculate_totals(self, invoice_id: str) -> dict:
        """Recalculate invoice subtotal, tax and total from line items."""
        from .utils import current_timestamp

        with self._guarded_write("calculate_totals", invoice_id) as items:
            invoice = next((i for i in items if i["id"] == invoice_id), None)
            if not invoice:
                raise NotFoundError(f"Invoice {invoice_id} not found")
            line_items = invoice.get("line_items", [])
            subtotal = 0.0
            for item in line_items:
                qty = float(item.get("quantity", 0))
                price = float(item.get("unit_price", 0))
                subtotal += qty * price
            discount_pct = float(invoice.get("discount_percent", 0))
            discount_amount = subtotal * (discount_pct / 100)
            after_discount = subtotal - discount_amount
            tax_rate = float(invoice.get("tax_rate", 0))
            tax_amount = after_discount * (tax_rate / 100)
            total = round(after_discount + tax_amount, 2)
            invoice["subtotal"] = round(subtotal, 2)
            invoice["discount_amount"] = round(discount_amount, 2)
            invoice["tax_amount"] = round(tax_amount, 2)
            invoice["total"] = total
            invoice["updated_at"] = current_timestamp()
        self._audit(
            "calculate_totals",
            invoice_id,
            {
                "subtotal": subtotal,
                "tax": tax_amount,
                "total": total,
            },
        )
        return invoice

    def apply_payment(self, invoice_id: str, amount: float, method: str) -> dict:
        """Record a payment against an invoice and update balance."""
        if amount <= 0:
            raise ValidationError("Payment amount must be positive")
        if len(method) > 50:
            raise ValidationError("payment method too long (max 50)")
        from .utils import current_timestamp, generate_id

        with self._guarded_write("apply_payment", invoice_id) as items:
            invoice = next((i for i in items if i["id"] == invoice_id), None)
            if not invoice:
                raise NotFoundError(f"Invoice {invoice_id} not found")
            total = float(invoice.get("total", 0))
            paid = float(invoice.get("amount_paid", 0))
            new_paid = paid + amount
            invoice["amount_paid"] = round(new_paid, 2)
            balance = round(total - new_paid, 2)
            invoice["balance_due"] = max(0, balance)
            if new_paid >= total:
                invoice["payment_status"] = "paid"
                invoice["paid_date"] = current_timestamp()
            elif new_paid > 0:
                invoice["payment_status"] = "partial"
            payments = invoice.get("payments", [])
            payments.append(
                {
                    "id": generate_id(),
                    "amount": amount,
                    "method": method,
                    "date": current_timestamp(),
                }
            )
            invoice["payments"] = payments
            invoice["updated_at"] = current_timestamp()
        self._audit(
            "apply_payment",
            invoice_id,
            {
                "amount": amount,
                "method": method,
                "balance": max(0, balance),
            },
        )
        return invoice

    def calculate_late_fee(self, invoice_id: str) -> dict:
        """Calculate late fees based on days overdue and penalty tiers."""
        invoice = self.get(invoice_id)
        if not invoice:
            raise NotFoundError(f"Invoice {invoice_id} not found")
        import datetime

        due = invoice.get("due_date", "")
        if not due:
            return {"invoice_id": invoice_id, "late_fee": 0, "days_overdue": 0}
        try:
            due_dt = datetime.datetime.fromisoformat(due.replace("Z", "+00:00"))
            now_dt = datetime.datetime.now(datetime.timezone.utc)
            days_overdue = max(0, (now_dt - due_dt).days)
        except (ValueError, TypeError):
            days_overdue = 0
        if days_overdue == 0:
            return {"invoice_id": invoice_id, "late_fee": 0, "days_overdue": 0}
        balance = float(invoice.get("balance_due", invoice.get("total", 0)))
        if days_overdue <= 30:
            rate = 0.015
        elif days_overdue <= 60:
            rate = 0.025
        elif days_overdue <= 90:
            rate = 0.05
        else:
            rate = 0.10
        late_fee = round(balance * rate, 2)
        return {
            "invoice_id": invoice_id,
            "days_overdue": days_overdue,
            "balance": balance,
            "rate": rate,
            "late_fee": late_fee,
        }

    def get_aging_report(self) -> dict:
        """Generate accounts receivable aging report with 30/60/90/120+ buckets."""
        import datetime

        items = self.list_unbound()
        now = datetime.datetime.now(datetime.timezone.utc)
        buckets: dict[str, list[dict]] = {
            "current": [],
            "30_days": [],
            "60_days": [],
            "90_days": [],
            "120_plus": [],
        }
        totals: dict[str, float] = {
            "current": 0,
            "30_days": 0,
            "60_days": 0,
            "90_days": 0,
            "120_plus": 0,
        }
        for inv in items:
            balance = float(inv.get("balance_due", 0))
            if balance <= 0:
                continue
            due = inv.get("due_date", "")
            try:
                due_dt = datetime.datetime.fromisoformat(due.replace("Z", "+00:00"))
                days = max(0, (now - due_dt).days)
            except (ValueError, TypeError):
                days = 999
            if days <= 0:
                bucket = "current"
            elif days <= 30:
                bucket = "30_days"
            elif days <= 60:
                bucket = "60_days"
            elif days <= 90:
                bucket = "90_days"
            else:
                bucket = "120_plus"
            buckets[bucket].append({"id": inv["id"], "balance": balance, "days": days})
            totals[bucket] += balance
        return {
            "buckets": {k: len(v) for k, v in buckets.items()},
            "totals": {k: round(v, 2) for k, v in totals.items()},
            "grand_total": round(sum(totals.values()), 2),
            "details": buckets,
        }

    def generate_invoice_number(self, prefix: str = "INV") -> str:
        """Generate a sequential invoice number."""
        if len(prefix) > 20:
            raise ValidationError("prefix too long (max 20)")
        items = self.list_unbound()
        existing_numbers: list[int] = []
        for inv in items:
            num = inv.get("invoice_number", "")
            if num.startswith(prefix + "-"):
                try:
                    existing_numbers.append(int(num[len(prefix) + 1 :]))
                except ValueError:
                    pass
        next_num = max(existing_numbers, default=0) + 1
        return f"{prefix}-{next_num:06d}"

    def void_invoice(self, invoice_id: str, reason: str) -> dict:
        """Void an invoice with reason, preventing further payments."""
        if len(reason) > 500:
            raise ValidationError("reason too long (max 500)")
        from .utils import current_timestamp

        with self._guarded_write("void_invoice", invoice_id) as items:
            invoice = next((i for i in items if i["id"] == invoice_id), None)
            if not invoice:
                raise NotFoundError(f"Invoice {invoice_id} not found")
            if invoice.get("payment_status") == "paid":
                raise ValidationError("Cannot void a fully paid invoice")
            invoice["payment_status"] = "voided"
            invoice["void_reason"] = reason
            invoice["voided_at"] = current_timestamp()
            invoice["updated_at"] = current_timestamp()
        self._audit("void_invoice", invoice_id, {"reason": reason})
        return invoice
