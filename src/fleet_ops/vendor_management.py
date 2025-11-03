"""Domain manager for vendors."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class VendorManagementManager(BaseManager):
    """Manager for vendors operations."""

    COLLECTION_NAME = "vendors"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"name", "vendor_type", "contact_email"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(str(data.get("name", ""))) > 200:
            raise ValidationError("name too long (max 200)")
        if len(str(data.get("vendor_type", ""))) > 50:
            raise ValidationError("vendor_type too long (max 50)")
        if len(str(data.get("contact_email", ""))) > 100:
            raise ValidationError("contact_email too long (max 100)")
        if len(str(data.get("phone", ""))) > 30:
            raise ValidationError("phone too long (max 30)")
        if len(str(data.get("address", ""))) > 300:
            raise ValidationError("address too long (max 300)")
        if len(str(data.get("tax_id", ""))) > 50:
            raise ValidationError("tax_id too long (max 50)")
        if len(str(data.get("payment_terms", ""))) > 50:
            raise ValidationError("payment_terms too long (max 50)")
        if len(str(data.get("notes", ""))) > 500:
            raise ValidationError("notes too long (max 500)")
        if len(str(data.get("website", ""))) > 200:
            raise ValidationError("website too long (max 200)")

    def _allowed_fields(self) -> set[str]:
        return {
            "rating",
            "name",
            "address",
            "notes",
            "vendor_type",
            "phone",
            "tax_id",
            "contact_email",
            "website",
            "payment_terms",
        }

    def evaluate_vendor(self, vendor_id: str, scores: dict) -> dict:
        """Evaluate a vendor across quality, delivery, price, service dimensions (each 1-10)."""
        dimensions = {"quality", "delivery", "price", "service"}
        missing = dimensions - set(scores.keys())
        if missing:
            raise ValidationError(f"Missing evaluation dimensions: {missing}")
        for dim, score in scores.items():
            if not isinstance(score, (int, float)) or score < 1 or score > 10:
                raise ValidationError(f"{dim} score must be between 1 and 10")
        weights = {"quality": 0.3, "delivery": 0.25, "price": 0.25, "service": 0.2}
        weighted_score = sum(scores[d] * weights[d] for d in dimensions)
        with self._guarded_write("evaluate", vendor_id) as items:
            vendor = next((v for v in items if v["id"] == vendor_id), None)
            if not vendor:
                raise NotFoundError(f"Vendor {vendor_id} not found")
            evaluations = vendor.get("evaluations", [])
            evaluations.append(
                {
                    "timestamp": current_timestamp(),
                    "scores": scores,
                    "weighted_score": round(weighted_score, 2),
                }
            )
            vendor["evaluations"] = evaluations
            vendor["current_score"] = round(weighted_score, 2)
            vendor["rating"] = (
                "preferred" if weighted_score >= 8 else "approved" if weighted_score >= 5 else "probation"
            )
            vendor["updated_at"] = current_timestamp()
        self._audit("evaluate", vendor_id, {"score": round(weighted_score, 2)})
        return vendor

    def record_purchase_order(self, vendor_id: str, po_number: str, amount: float, items_desc: str) -> dict:
        """Record a purchase order placed with a vendor."""
        if len(po_number) > 50:
            raise ValidationError("po_number too long (max 50)")
        if len(items_desc) > 500:
            raise ValidationError("items_desc too long (max 500)")
        if amount <= 0:
            raise ValidationError("Amount must be positive")
        with self._guarded_write("purchase_order", vendor_id) as items:
            vendor = next((v for v in items if v["id"] == vendor_id), None)
            if not vendor:
                raise NotFoundError(f"Vendor {vendor_id} not found")
            orders = vendor.get("purchase_orders", [])
            orders.append(
                {
                    "po_number": po_number,
                    "amount": round(amount, 2),
                    "description": items_desc,
                    "date": current_timestamp(),
                }
            )
            vendor["purchase_orders"] = orders
            vendor["total_spend"] = round(sum(o["amount"] for o in orders), 2)
            vendor["order_count"] = len(orders)
            vendor["updated_at"] = current_timestamp()
        self._audit("purchase_order", vendor_id, {"po": po_number, "amount": amount})
        return vendor

    def get_vendor_spend_analysis(self, vendor_type: str | None = None) -> dict:
        """Analyze spending across vendors, optionally filtered by type."""
        vendors = self.list_unbound()
        if vendor_type:
            if len(vendor_type) > 50:
                raise ValidationError("vendor_type too long (max 50)")
            vendors = [v for v in vendors if v.get("vendor_type") == vendor_type]
        total_spend = sum(v.get("total_spend", 0) for v in vendors)
        active = [v for v in vendors if v.get("order_count", 0) > 0]
        spend_by_vendor = sorted(
            [
                {"name": v.get("name"), "spend": v.get("total_spend", 0), "orders": v.get("order_count", 0)}
                for v in active
            ],
            key=lambda x: x["spend"],
            reverse=True,
        )
        top_80_cutoff = total_spend * 0.8
        cumulative = 0.0
        top_vendors = 0
        for sv in spend_by_vendor:
            cumulative += sv["spend"]
            top_vendors += 1
            if cumulative >= top_80_cutoff:
                break
        return {
            "total_vendors": len(vendors),
            "active_vendors": len(active),
            "total_spend": round(total_spend, 2),
            "avg_spend": round(total_spend / max(len(active), 1), 2),
            "top_80pct_vendors": top_vendors,
            "spend_concentration": round(top_vendors / max(len(active), 1) * 100, 1) if active else 0,
            "top_5_vendors": spend_by_vendor[:5],
        }

    def blacklist_vendor(self, vendor_id: str, reason: str) -> dict:
        """Blacklist a vendor, preventing new purchase orders."""
        if len(reason) > 500:
            raise ValidationError("reason too long (max 500)")
        with self._guarded_write("blacklist", vendor_id) as items:
            vendor = next((v for v in items if v["id"] == vendor_id), None)
            if not vendor:
                raise NotFoundError(f"Vendor {vendor_id} not found")
            if vendor.get("blacklisted"):
                raise ValidationError("Vendor already blacklisted")
            vendor["blacklisted"] = True
            vendor["blacklist_reason"] = reason
            vendor["blacklisted_at"] = current_timestamp()
            vendor["rating"] = "blacklisted"
            vendor["updated_at"] = current_timestamp()
        self._audit("blacklist", vendor_id, {"reason": reason})
        return vendor
