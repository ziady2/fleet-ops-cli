"""Fleet operations parts inventory module."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .validators import sanitize_text


class PartsInventoryManager(BaseManager):
    """Manager for parts operations."""

    COLLECTION_NAME = "parts"

    def _validate_data(self, data: dict) -> None:
        """Validate required fields and string lengths."""
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"part_name", "part_number", "quantity", "unit_cost"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("part_number", "")) > 50:
            raise ValidationError("part_number too long (max 50)")
        if len(data.get("part_name", "")) > 200:
            raise ValidationError("part_name too long (max 200)")
        if len(data.get("supplier", "")) > 200:
            raise ValidationError("supplier too long (max 200)")
        if len(data.get("warehouse_location", "")) > 100:
            raise ValidationError("warehouse_location too long (max 100)")

    def _allowed_fields(self) -> set[str]:
        """Fields allowed in update operations."""
        return {
            "category",
            "notes",
            "part_name",
            "part_number",
            "quantity",
            "reorder_point",
            "reorder_quantity",
            "shelf_life_days",
            "supplier",
            "tags",
            "unit_cost",
            "vehicle_compatibility",
            "warehouse_location",
            "weight_kg",
        }

    def check_reorder_needed(self) -> list[dict]:
        """Find parts whose quantity has fallen below reorder point."""
        items = self.list_unbound()
        needs_reorder = []
        for part in items:
            qty = int(part.get("quantity", 0))
            reorder_pt = int(part.get("reorder_point", 0))
            if reorder_pt > 0 and qty <= reorder_pt:
                needs_reorder.append(
                    {
                        "part_id": part["id"],
                        "part_number": part.get("part_number"),
                        "part_name": part.get("part_name"),
                        "current_qty": qty,
                        "reorder_point": reorder_pt,
                        "reorder_quantity": int(part.get("reorder_quantity", 10)),
                        "deficit": reorder_pt - qty,
                    }
                )
        return sorted(needs_reorder, key=lambda x: x["deficit"], reverse=True)

    def consume_part(self, part_id: str, quantity: int, work_order_id: str = "") -> dict:
        """Deduct quantity from inventory for a maintenance job."""
        if quantity <= 0:
            raise ValidationError("quantity must be positive")
        if len(work_order_id) > 100:
            raise ValidationError("work_order_id too long (max 100)")
        from .utils import current_timestamp

        with self._guarded_write("consume_part", part_id) as items:
            part = next((p for p in items if p["id"] == part_id), None)
            if not part:
                raise NotFoundError(f"Part {part_id} not found")
            current = int(part.get("quantity", 0))
            if quantity > current:
                raise ValidationError(f"Insufficient stock: {current} available, {quantity} requested")
            part["quantity"] = current - quantity
            usage = part.get("usage_history", [])
            usage.append(
                {
                    "quantity": quantity,
                    "work_order": work_order_id,
                    "consumed_at": current_timestamp(),
                }
            )
            part["usage_history"] = usage[-100:]
            part["updated_at"] = current_timestamp()
        self._audit(
            "consume_part",
            part_id,
            {
                "quantity": quantity,
                "work_order": work_order_id,
                "remaining": part["quantity"],
            },
        )
        return part

    def receive_shipment(self, part_id: str, quantity: int, supplier: str = "", cost_per_unit: float = 0) -> dict:
        """Receive new parts into inventory."""
        if quantity <= 0:
            raise ValidationError("quantity must be positive")
        if len(supplier) > 200:
            raise ValidationError("supplier too long (max 200)")
        from .utils import current_timestamp

        with self._guarded_write("receive_shipment", part_id) as items:
            part = next((p for p in items if p["id"] == part_id), None)
            if not part:
                raise NotFoundError(f"Part {part_id} not found")
            current = int(part.get("quantity", 0))
            part["quantity"] = current + quantity
            if cost_per_unit > 0:
                old_cost = float(part.get("unit_cost", 0))
                total_old = old_cost * current
                total_new = cost_per_unit * quantity
                part["unit_cost"] = round((total_old + total_new) / (current + quantity), 4)
            receipts = part.get("receipt_history", [])
            receipts.append(
                {
                    "quantity": quantity,
                    "supplier": supplier,
                    "cost_per_unit": cost_per_unit,
                    "received_at": current_timestamp(),
                }
            )
            part["receipt_history"] = receipts[-100:]
            part["updated_at"] = current_timestamp()
        self._audit(
            "receive_shipment",
            part_id,
            {
                "quantity": quantity,
                "supplier": supplier,
                "new_total": part["quantity"],
            },
        )
        return part

    def abc_analysis(self) -> dict:
        """Classify inventory using ABC analysis based on annual usage value."""
        items = self.list_unbound()
        part_values = []
        for part in items:
            usage_count = len(part.get("usage_history", []))
            unit_cost = float(part.get("unit_cost", 0))
            annual_value = usage_count * unit_cost
            part_values.append(
                {
                    "part_id": part["id"],
                    "part_number": part.get("part_number"),
                    "annual_value": round(annual_value, 2),
                    "usage_count": usage_count,
                }
            )
        part_values.sort(key=lambda x: x["annual_value"], reverse=True)
        total_value = sum(p["annual_value"] for p in part_values) or 1
        cumulative = 0.0
        for p in part_values:
            cumulative += p["annual_value"]
            pct = (cumulative / total_value) * 100
            if pct <= 80:
                p["class"] = "A"
            elif pct <= 95:
                p["class"] = "B"
            else:
                p["class"] = "C"
        a_count = sum(1 for p in part_values if p["class"] == "A")
        b_count = sum(1 for p in part_values if p["class"] == "B")
        c_count = sum(1 for p in part_values if p["class"] == "C")
        return {
            "total_parts": len(part_values),
            "classification": {"A": a_count, "B": b_count, "C": c_count},
            "details": part_values,
        }

    def check_expired_parts(self) -> list[dict]:
        """Find parts that have exceeded their shelf life."""
        import datetime

        items = self.list_unbound()
        now = datetime.datetime.now(datetime.timezone.utc)
        expired = []
        for part in items:
            shelf_life = int(part.get("shelf_life_days", 0))
            if shelf_life <= 0:
                continue
            created = part.get("created_at", "")
            try:
                created_dt = datetime.datetime.fromisoformat(created.replace("Z", "+00:00"))
                expiry = created_dt + datetime.timedelta(days=shelf_life)
                if now > expiry:
                    expired.append(
                        {
                            "part_id": part["id"],
                            "part_number": part.get("part_number"),
                            "part_name": part.get("part_name"),
                            "quantity": int(part.get("quantity", 0)),
                            "expired_days_ago": (now - expiry).days,
                        }
                    )
            except (ValueError, TypeError):
                pass
        return sorted(expired, key=lambda x: x["expired_days_ago"], reverse=True)

    def get_inventory_valuation(self) -> dict:
        """Calculate total inventory value and breakdown by category."""
        items = self.list_unbound()
        by_category: dict[str, dict[str, float]] = {}
        grand_total = 0.0
        total_items = 0
        for part in items:
            qty = int(part.get("quantity", 0))
            cost = float(part.get("unit_cost", 0))
            value = qty * cost
            cat = part.get("category", "uncategorized")
            if cat not in by_category:
                by_category[cat] = {"count": 0, "quantity": 0, "value": 0.0}
            by_category[cat]["count"] += 1
            by_category[cat]["quantity"] += qty
            by_category[cat]["value"] += value
            grand_total += value
            total_items += qty
        return {
            "total_skus": len(items),
            "total_items": total_items,
            "total_value": round(grand_total, 2),
            "by_category": {
                k: {kk: round(vv, 2) if isinstance(vv, float) else int(vv) for kk, vv in v.items()}
                for k, v in by_category.items()
            },
        }
