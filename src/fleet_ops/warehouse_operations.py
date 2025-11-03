"""Manager for warehouse items operations."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .validators import sanitize_text


class WarehouseOperationsManager(BaseManager):
    """Manage warehouse items."""

    COLLECTION_NAME = "warehouse_items"

    def _validate_data(self, data: dict) -> None:
        """Validate input data before creation."""
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"item_code", "item_name", "quantity", "warehouse_id"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("item_code", "")) > 50:
            raise ValidationError("item_code too long (max 50)")
        if len(data.get("item_name", "")) > 200:
            raise ValidationError("item_name too long (max 200)")
        if len(data.get("warehouse_id", "")) > 100:
            raise ValidationError("warehouse_id too long (max 100)")
        if len(data.get("location_bin", "")) > 50:
            raise ValidationError("location_bin too long (max 50)")
        if len(data.get("category", "")) > 100:
            raise ValidationError("category too long (max 100)")
        if len(data.get("supplier", "")) > 200:
            raise ValidationError("supplier too long (max 200)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        """Return fields allowed in update()."""
        return {
            "category",
            "item_code",
            "item_name",
            "location_bin",
            "max_stock",
            "notes",
            "quantity",
            "reorder_level",
            "supplier",
            "tags",
            "unit_price",
            "unit_weight",
            "warehouse_id",
        }

    def adjust_quantity(self, item_id: str, adjustment: int) -> dict:
        """Adjust warehouse item quantity."""
        from .utils import current_timestamp

        with self._guarded_write("adjust_quantity", item_id) as items:
            item = next((i for i in items if i["id"] == item_id), None)
            if not item:
                raise NotFoundError(f"Item {item_id} not found")
            item["quantity"] = item.get("quantity", 0) + adjustment
            if item["quantity"] < 0:
                raise ValidationError("Quantity cannot be negative")
            item["updated_at"] = current_timestamp()
        self._audit(
            "adjust_quantity",
            item_id,
            {"adjustment": adjustment},
        )
        return item

    def get_by_warehouse(self, warehouse_id: str) -> list[dict]:
        """Get records by warehouse_id."""
        items = self.list_unbound()
        return [i for i in items if i.get("warehouse_id") == warehouse_id]

    def get_low_stock(self) -> list[dict]:
        """Get items below reorder level."""
        items = self.list_unbound()
        return [i for i in items if i.get("quantity", 0) <= i.get("reorder_level", 0)]

    def archive_record(self, record_id: str, reason: str = "") -> dict:
        """Archive a record by marking it as archived."""
        if len(reason) > 500:
            raise ValidationError("reason too long (max 500)")
        from .utils import current_timestamp

        with self._guarded_write("archive", record_id) as items:
            record = next((r for r in items if r["id"] == record_id), None)
            if not record:
                raise NotFoundError(f"Record {record_id} not found")
            record["archived"] = True
            record["archived_at"] = current_timestamp()
            record["archive_reason"] = reason
            record["updated_at"] = current_timestamp()
        self._audit("archive", record_id, {"reason": reason})
        return record

    def restore_record(self, record_id: str) -> dict:
        """Restore a previously archived record."""
        from .utils import current_timestamp

        with self._guarded_write("restore", record_id) as items:
            record = next((r for r in items if r["id"] == record_id), None)
            if not record:
                raise NotFoundError(f"Record {record_id} not found")
            if not record.get("archived"):
                raise ValidationError(f"Record {record_id} is not archived")
            record["archived"] = False
            record.pop("archived_at", None)
            record.pop("archive_reason", None)
            record["updated_at"] = current_timestamp()
        self._audit("restore", record_id, {})
        return record

    def get_active_records(self) -> list[dict]:
        """Get all non-archived records."""
        items = self.list_unbound()
        return [r for r in items if not r.get("archived", False)]

    def get_archived_records(self) -> list[dict]:
        """Get all archived records."""
        items = self.list_unbound()
        return [r for r in items if r.get("archived", False)]

    def get_summary(self) -> dict:
        """Get summary statistics for all records."""
        items = self.list_unbound()
        active = [r for r in items if not r.get("archived", False)]
        archived = [r for r in items if r.get("archived", False)]
        all_tags: dict[str, int] = {}
        for item in items:
            for tag in item.get("tags", []):
                all_tags[tag] = all_tags.get(tag, 0) + 1
        return {
            "total_records": len(items),
            "active_records": len(active),
            "archived_records": len(archived),
            "top_tags": dict(sorted(all_tags.items(), key=lambda x: x[1], reverse=True)[:10]),
        }

    def bulk_archive(self, record_ids: list[str], reason: str = "") -> dict:
        """Archive multiple records at once."""
        if len(reason) > 500:
            raise ValidationError("reason too long (max 500)")
        archived: list[str] = []
        errors: list[dict] = []
        for rid in record_ids:
            try:
                self.archive_record(rid, reason)
                archived.append(rid)
            except (NotFoundError, ValidationError) as exc:
                errors.append({"id": rid, "error": str(exc)})
        return {"archived": archived, "errors": errors}

    def get_by_priority(self, priority: str) -> list[dict]:
        """Get records filtered by priority level."""
        items = self.list_unbound()
        return [r for r in items if r.get("priority") == priority]

    def get_high_priority(self) -> list[dict]:
        """Get records with high or critical priority."""
        items = self.list_unbound()
        return [r for r in items if r.get("priority") in ("high", "critical")]

    def count_by_field(self, field: str) -> dict[str, int]:
        """Count records grouped by a field value."""
        items = self.list_unbound()
        counts: dict[str, int] = {}
        for item in items:
            val = str(item.get(field, "unknown"))
            counts[val] = counts.get(val, 0) + 1
        return counts

    def get_recent(self, limit: int = 20) -> list[dict]:
        """Get the most recently created records."""
        items = self.list_unbound()
        sorted_items = sorted(items, key=lambda x: x.get("created_at", ""), reverse=True)
        return sorted_items[:limit]

    def get_modified_since(self, since_date: str) -> list[dict]:
        """Get records modified after the given date."""
        items = self.list_unbound()
        return [r for r in items if r.get("updated_at", "") >= since_date]

    def calculate_space_utilization(self, warehouse_id: str, total_sqft: float) -> dict:
        """Calculate warehouse space utilization metrics."""
        if total_sqft <= 0:
            raise ValidationError("Total square footage must be positive")
        records = self.list_unbound()
        wh_records = [r for r in records if r.get("warehouse_id") == warehouse_id]
        occupied_sqft = sum(r.get("space_used_sqft", 0) for r in wh_records)
        utilization = occupied_sqft / total_sqft * 100
        pallet_count = sum(r.get("pallet_count", 0) for r in wh_records)
        return {
            "warehouse_id": warehouse_id,
            "total_sqft": total_sqft,
            "occupied_sqft": round(occupied_sqft, 1),
            "available_sqft": round(max(0, total_sqft - occupied_sqft), 1),
            "utilization_pct": round(min(100, utilization), 1),
            "total_pallets": pallet_count,
            "status": (
                "overcapacity"
                if utilization > 100
                else "full" if utilization > 95 else "optimal" if utilization > 70 else "underutilized"
            ),
        }

    def pick_efficiency_rate(self, warehouse_id: str) -> dict:
        """Calculate pick efficiency metrics for a warehouse."""
        records = self.list_unbound()
        wh_records = [r for r in records if r.get("warehouse_id") == warehouse_id]
        total_picks = sum(r.get("picks_completed", 0) for r in wh_records)
        total_errors = sum(r.get("pick_errors", 0) for r in wh_records)
        total_hours = sum(r.get("labor_hours", 0) for r in wh_records)
        accuracy = (total_picks - total_errors) / max(total_picks, 1) * 100
        picks_per_hour = total_picks / max(total_hours, 1)
        return {
            "warehouse_id": warehouse_id,
            "total_picks": total_picks,
            "total_errors": total_errors,
            "accuracy_pct": round(accuracy, 2),
            "picks_per_hour": round(picks_per_hour, 1),
            "labor_hours": round(total_hours, 1),
            "efficiency_grade": "A" if accuracy >= 99.5 else "B" if accuracy >= 99 else "C" if accuracy >= 98 else "D",
        }

    def inventory_turnover(self, warehouse_id: str) -> dict:
        """Calculate inventory turnover ratio."""
        records = self.list_unbound()
        wh_records = [r for r in records if r.get("warehouse_id") == warehouse_id]
        total_cogs = sum(r.get("cost_of_goods_sold", 0) for r in wh_records)
        avg_inventory = sum(r.get("inventory_value", 0) for r in wh_records) / max(len(wh_records), 1)
        turnover = total_cogs / max(avg_inventory, 1)
        days_on_hand = 365 / max(turnover, 0.01)
        return {
            "warehouse_id": warehouse_id,
            "total_cogs": round(total_cogs, 2),
            "avg_inventory_value": round(avg_inventory, 2),
            "turnover_ratio": round(turnover, 2),
            "days_on_hand": round(days_on_hand, 1),
            "assessment": (
                "excellent" if turnover > 12 else "good" if turnover > 6 else "average" if turnover > 3 else "slow"
            ),
        }
