"""Manager for freight invoices operations."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .validators import sanitize_text


class FreightBillingManager(BaseManager):
    """Manage freight invoices."""

    COLLECTION_NAME = "freight_invoices"

    def _validate_data(self, data: dict) -> None:
        """Validate input data before creation."""
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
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

    def _allowed_fields(self) -> set[str]:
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

    def get_by_customer(self, customer_id: str) -> list[dict]:
        """Get records by customer_id."""
        items = self.list_unbound()
        return [i for i in items if i.get("customer_id") == customer_id]

    def get_overdue_invoices(self) -> list[dict]:
        """Get all overdue invoices."""
        from .utils import current_timestamp

        now = current_timestamp()
        items = self.list_unbound()
        return [i for i in items if i.get("due_date", "") < now and i.get("payment_status") != "paid"]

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

    def calculate_freight_charges(
        self, shipment_id: str, rate_per_mile: float = 2.50, fuel_surcharge_pct: float = 0.15
    ) -> dict:
        """Calculate total freight charges including fuel surcharge and accessorials."""
        if rate_per_mile <= 0:
            raise ValidationError("Rate per mile must be positive")
        if fuel_surcharge_pct < 0:
            raise ValidationError("Fuel surcharge cannot be negative")
        records = self.list_unbound()
        record = next((r for r in records if r["id"] == shipment_id), None)
        if not record:
            raise NotFoundError(f"Shipment {shipment_id} not found")
        distance = record.get("distance_miles", 0)
        weight = record.get("weight_lbs", 0)
        linehaul = distance * rate_per_mile
        fuel_surcharge = linehaul * fuel_surcharge_pct
        accessorials = record.get("accessorial_charges", 0)
        min_charge = max(weight / 1000 * 50, 150)
        subtotal = max(linehaul + fuel_surcharge + accessorials, min_charge)
        return {
            "shipment_id": shipment_id,
            "distance_miles": distance,
            "weight_lbs": weight,
            "linehaul": round(linehaul, 2),
            "fuel_surcharge": round(fuel_surcharge, 2),
            "accessorials": round(accessorials, 2),
            "min_charge_applied": subtotal == min_charge,
            "total_charges": round(subtotal, 2),
            "effective_rate": round(subtotal / max(distance, 1), 2),
        }

    def invoice_aging_report(self) -> dict:
        """Generate an aging report for unpaid freight invoices."""
        from datetime import datetime

        records = self.list_unbound()
        unpaid = [r for r in records if not r.get("paid")]
        buckets = {"current": 0.0, "30_days": 0.0, "60_days": 0.0, "90_plus": 0.0}
        bucket_counts = {"current": 0, "30_days": 0, "60_days": 0, "90_plus": 0}
        now = datetime.utcnow()
        for inv in unpaid:
            created = inv.get("created_at", "")
            amount = inv.get("total_charges", 0)
            try:
                inv_date = datetime.fromisoformat(created.replace("Z", "+00:00"))
                days_old = (now - inv_date).days
            except (ValueError, AttributeError):
                days_old = 0
            if days_old <= 30:
                buckets["current"] += amount
                bucket_counts["current"] += 1
            elif days_old <= 60:
                buckets["30_days"] += amount
                bucket_counts["30_days"] += 1
            elif days_old <= 90:
                buckets["60_days"] += amount
                bucket_counts["60_days"] += 1
            else:
                buckets["90_plus"] += amount
                bucket_counts["90_plus"] += 1
        return {
            "total_unpaid": len(unpaid),
            "total_outstanding": round(sum(buckets.values()), 2),
            "aging_amounts": {k: round(v, 2) for k, v in buckets.items()},
            "aging_counts": bucket_counts,
            "collection_risk": "high" if buckets["90_plus"] > 0 else "medium" if buckets["60_days"] > 0 else "low",
        }

    def revenue_by_lane(self) -> dict:
        """Analyze revenue by shipping lane (origin-destination pair)."""
        records = self.list_unbound()
        lanes: dict[str, dict] = {}
        for r in records:
            origin = r.get("origin", "unknown")
            dest = r.get("destination", "unknown")
            lane_key = f"{origin} -> {dest}"
            if lane_key not in lanes:
                lanes[lane_key] = {"revenue": 0.0, "shipments": 0, "total_miles": 0.0}
            lanes[lane_key]["revenue"] += r.get("total_charges", 0)
            lanes[lane_key]["shipments"] += 1
            lanes[lane_key]["total_miles"] += r.get("distance_miles", 0)
        top_lanes = sorted(lanes.items(), key=lambda x: x[1]["revenue"], reverse=True)[:10]
        return {
            "total_lanes": len(lanes),
            "total_revenue": round(sum(d["revenue"] for d in lanes.values()), 2),
            "top_lanes": [
                {
                    "lane": k,
                    "revenue": round(v["revenue"], 2),
                    "shipments": v["shipments"],
                    "avg_per_shipment": round(v["revenue"] / max(v["shipments"], 1), 2),
                }
                for k, v in top_lanes
            ],
        }
