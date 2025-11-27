"""Manager for dispatch orders operations."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError


class DispatchOperationsManager(BaseManager):
    """Manage dispatch orders."""

    COLLECTION_NAME = "dispatch_orders"

    def _validate_data(self, data: dict) -> None:
        """Validate input data before creation."""
        required = {"destination", "driver_id", "order_number", "vehicle_id"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("order_number", "")) > 100:
            raise ValidationError("order_number too long (max 100)")
        if len(data.get("destination", "")) > 200:
            raise ValidationError("destination too long (max 200)")
        if len(data.get("origin", "")) > 200:
            raise ValidationError("origin too long (max 200)")
        if len(data.get("cargo_description", "")) > 500:
            raise ValidationError("cargo_description too long (max 500)")
        if len(data.get("contact_phone", "")) > 20:
            raise ValidationError("contact_phone too long (max 20)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        """Return fields allowed in update()."""
        return {
            "cargo_description",
            "contact_phone",
            "customer_id",
            "destination",
            "dispatch_time",
            "driver_id",
            "estimated_arrival",
            "notes",
            "order_number",
            "origin",
            "priority",
            "tags",
            "vehicle_id",
        }

    def assign_to_driver(self, order_id: str, driver_id: str) -> dict:
        """Assign a dispatch order to a driver."""
        from .utils import current_timestamp

        with self._guarded_write("assign_to_driver", order_id) as items:
            order = next((o for o in items if o["id"] == order_id), None)
            if not order:
                raise NotFoundError(f"Order {order_id} not found")
            order["driver_id"] = driver_id
            order["updated_at"] = current_timestamp()
        self._audit(
            "assign_to_driver",
            order_id,
            {"driver_id": driver_id},
        )
        return order

    def get_by_driver(self, driver_id: str) -> list[dict]:
        """Get records by driver_id."""
        items = self.list_unbound()
        return [i for i in items if i.get("driver_id") == driver_id]

    def get_active_dispatches(self) -> list[dict]:
        """Get all active dispatch orders."""
        items = self.list_unbound()
        return [o for o in items if o.get("delivered_at") is None]

    def mark_delivered(self, order_id: str, delivery_notes: str = "") -> dict:
        """Mark a dispatch order as delivered."""
        from .utils import current_timestamp

        with self._guarded_write("mark_delivered", order_id) as items:
            order = next((o for o in items if o["id"] == order_id), None)
            if not order:
                raise NotFoundError(f"Order {order_id} not found")
            order["delivered_at"] = current_timestamp()
            order["delivery_notes"] = delivery_notes
            order["updated_at"] = current_timestamp()
        self._audit(
            "mark_delivered",
            order_id,
            {"delivery_notes": delivery_notes},
        )
        return order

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
