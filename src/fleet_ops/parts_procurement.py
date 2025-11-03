"""Parts procurement and supply chain management."""

from .base_manager import BaseManager
from .exceptions import ValidationError
from .validators import sanitize_text


class PartsProcurementManager(BaseManager):
    """Parts procurement and supply chain management."""

    COLLECTION_NAME = "parts_procurement"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"supplier", "quantity", "part_number", "part_name"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("part_number", "")) > 50:
            raise ValidationError("part_number too long (max 50)")
        if len(data.get("part_name", "")) > 200:
            raise ValidationError("part_name too long (max 200)")
        if len(data.get("supplier", "")) > 200:
            raise ValidationError("supplier too long (max 200)")
        if len(data.get("warehouse_location", "")) > 200:
            raise ValidationError("warehouse_location too long (max 200)")

    def _allowed_fields(self) -> set:
        return {
            "bulk_discount_pct",
            "category",
            "condition",
            "delivery_date",
            "economic_order_qty",
            "freight_cost",
            "lead_time_days",
            "notes",
            "oem_compatible",
            "order_date",
            "part_name",
            "part_number",
            "quantity",
            "reorder_point",
            "safety_stock",
            "supplier",
            "tags",
            "total_price",
            "unit_price",
            "warehouse_location",
            "warranty_months",
        }

    def calculate_eoq(
        self, part_number: str, annual_demand: int, ordering_cost: float, holding_cost_pct: float
    ) -> dict:
        """Compute calculate eoq."""

        import math

        if annual_demand <= 0:
            raise ValidationError("Annual demand must be positive")
        if ordering_cost <= 0:
            raise ValidationError("Ordering cost must be positive")
        if holding_cost_pct <= 0:
            raise ValidationError("Holding cost percentage must be positive")
        items = self.list_unbound()
        part_items = [i for i in items if i.get("part_number") == part_number]
        if not part_items:
            avg_unit_price = 0.0
        else:
            prices = [float(i.get("unit_price", 0)) for i in part_items if float(i.get("unit_price", 0)) > 0]
            avg_unit_price = sum(prices) / len(prices) if prices else 0.0
        holding_cost = avg_unit_price * holding_cost_pct / 100
        if holding_cost <= 0:
            holding_cost = 1.0
        eoq = round(math.sqrt(2 * annual_demand * ordering_cost / holding_cost))
        orders_per_year = round(annual_demand / eoq, 1) if eoq > 0 else 0
        total_ordering_cost = round(orders_per_year * ordering_cost, 2)
        total_holding_cost = round(eoq / 2 * holding_cost, 2)
        total_cost = round(total_ordering_cost + total_holding_cost, 2)
        return {
            "part_number": part_number,
            "economic_order_quantity": eoq,
            "orders_per_year": orders_per_year,
            "avg_unit_price": round(avg_unit_price, 2),
            "total_ordering_cost": total_ordering_cost,
            "total_holding_cost": total_holding_cost,
            "total_inventory_cost": total_cost,
            "reorder_interval_days": round(365 / orders_per_year) if orders_per_year > 0 else 0,
        }

    def supplier_performance_scorecard(self) -> dict:
        """Compute supplier performance scorecard."""

        items = self.list_unbound()
        suppliers: dict[str, dict] = {}
        for item in items:
            supplier = item.get("supplier", "unknown")
            if supplier not in suppliers:
                suppliers[supplier] = {
                    "orders": 0,
                    "total_spend": 0.0,
                    "on_time": 0,
                    "lead_times": [],
                    "quality_issues": 0,
                }
            suppliers[supplier]["orders"] += 1
            suppliers[supplier]["total_spend"] += float(item.get("total_price", 0))
            lead = int(item.get("lead_time_days", 0))
            if lead > 0:
                suppliers[supplier]["lead_times"].append(lead)
            order_date = item.get("order_date", "")
            delivery_date = item.get("delivery_date", "")
            if order_date and delivery_date and lead > 0:
                from datetime import datetime

                try:
                    ordered = datetime.fromisoformat(order_date)
                    delivered = datetime.fromisoformat(delivery_date)
                    actual_days = (delivered - ordered).days
                    if actual_days <= lead:
                        suppliers[supplier]["on_time"] += 1
                except (ValueError, TypeError):
                    pass
        scorecards: list[dict] = []
        for supplier, data in suppliers.items():
            orders = data["orders"]
            leads = data["lead_times"]
            avg_lead = round(sum(leads) / len(leads), 1) if leads else 0.0
            on_time_rate = round(data["on_time"] / orders * 100, 1) if orders > 0 else 0.0
            score = round(on_time_rate * 0.6 + (100 - min(avg_lead, 100)) * 0.4, 1)
            scorecards.append(
                {
                    "supplier": supplier,
                    "total_orders": orders,
                    "total_spend": round(data["total_spend"], 2),
                    "on_time_rate": on_time_rate,
                    "avg_lead_time_days": avg_lead,
                    "performance_score": score,
                }
            )
        scorecards.sort(key=lambda x: x["performance_score"], reverse=True)
        return {"suppliers": scorecards, "total_suppliers": len(scorecards)}

    def reorder_alerts(self) -> list[dict]:
        """Compute reorder alerts."""

        items = self.list_unbound()
        inventory: dict[str, dict] = {}
        for item in items:
            pn = item.get("part_number", "")
            qty = int(item.get("quantity", 0))
            reorder_pt = int(item.get("reorder_point", 0))
            safety = int(item.get("safety_stock", 0))
            if pn not in inventory:
                inventory[pn] = {
                    "part_name": item.get("part_name", ""),
                    "total_qty": 0,
                    "reorder_point": reorder_pt,
                    "safety_stock": safety,
                    "last_supplier": item.get("supplier", ""),
                    "last_unit_price": float(item.get("unit_price", 0)),
                }
            inventory[pn]["total_qty"] += qty
        alerts: list[dict] = []
        for pn, data in inventory.items():
            if data["reorder_point"] > 0 and data["total_qty"] <= data["reorder_point"]:
                urgency = "critical" if data["total_qty"] <= data["safety_stock"] else "warning"
                suggested_qty = max(data["reorder_point"] * 2 - data["total_qty"], 1)
                alerts.append(
                    {
                        "part_number": pn,
                        "part_name": data["part_name"],
                        "current_stock": data["total_qty"],
                        "reorder_point": data["reorder_point"],
                        "safety_stock": data["safety_stock"],
                        "urgency": urgency,
                        "suggested_order_qty": suggested_qty,
                        "estimated_cost": round(suggested_qty * data["last_unit_price"], 2),
                        "suggested_supplier": data["last_supplier"],
                    }
                )
        alerts.sort(key=lambda x: x["current_stock"])
        return alerts

    def spend_analysis(self) -> dict:
        """Compute spend analysis."""

        items = self.list_unbound()
        by_category: dict[str, dict] = {}
        by_supplier: dict[str, float] = {}
        total_spend = 0.0
        total_freight = 0.0
        for item in items:
            cat = item.get("category", "uncategorized")
            supplier = item.get("supplier", "unknown")
            spend = float(item.get("total_price", 0))
            freight = float(item.get("freight_cost", 0))
            total_spend += spend
            total_freight += freight
            by_supplier[supplier] = by_supplier.get(supplier, 0) + spend
            if cat not in by_category:
                by_category[cat] = {"spend": 0.0, "orders": 0, "items": 0}
            by_category[cat]["spend"] += spend
            by_category[cat]["orders"] += 1
            by_category[cat]["items"] += int(item.get("quantity", 0))
        for data in by_category.values():
            data["spend"] = round(data["spend"], 2)
            data["pct_of_total"] = round(data["spend"] / total_spend * 100, 1) if total_spend > 0 else 0.0
        top_suppliers = sorted(by_supplier.items(), key=lambda x: x[1], reverse=True)[:5]
        return {
            "total_spend": round(total_spend, 2),
            "total_freight": round(total_freight, 2),
            "freight_pct": round(total_freight / total_spend * 100, 1) if total_spend > 0 else 0.0,
            "by_category": by_category,
            "top_suppliers": [{"supplier": s, "spend": round(v, 2)} for s, v in top_suppliers],
            "total_orders": len(items),
        }

    def place_order(self, part_number: str, supplier: str, quantity: int, unit_price: float) -> dict:
        """Compute place order."""

        if quantity <= 0:
            raise ValidationError("Quantity must be positive")
        if unit_price < 0:
            raise ValidationError("Unit price cannot be negative")
        if len(part_number) > 50:
            raise ValidationError("Part number too long (max 50)")
        if len(supplier) > 200:
            raise ValidationError("Supplier name too long (max 200)")
        total = round(quantity * unit_price, 2)
        data = {
            "part_number": part_number,
            "part_name": part_number,
            "supplier": supplier,
            "quantity": quantity,
            "unit_price": unit_price,
            "total_price": total,
        }
        return self.create(data)
