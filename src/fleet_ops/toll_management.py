"""Manager for toll records operations."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .validators import sanitize_text


class TollManagementManager(BaseManager):
    """Manage toll records."""

    COLLECTION_NAME = "toll_records"

    def _validate_data(self, data: dict) -> None:
        """Validate input data before creation."""
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"amount", "date", "toll_plaza", "vehicle_id"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("toll_plaza", "")) > 200:
            raise ValidationError("toll_plaza too long (max 200)")
        if len(data.get("transponder_id", "")) > 100:
            raise ValidationError("transponder_id too long (max 100)")
        if len(data.get("payment_method", "")) > 50:
            raise ValidationError("payment_method too long (max 50)")
        if len(data.get("receipt_number", "")) > 100:
            raise ValidationError("receipt_number too long (max 100)")
        if len(data.get("currency", "")) > 10:
            raise ValidationError("currency too long (max 10)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        """Return fields allowed in update()."""
        return {
            "amount",
            "category",
            "currency",
            "date",
            "notes",
            "payment_method",
            "receipt_number",
            "route_id",
            "tags",
            "toll_plaza",
            "transponder_id",
            "vehicle_id",
        }

    def get_by_vehicle(self, vehicle_id: str) -> list[dict]:
        """Get records by vehicle_id."""
        items = self.list_unbound()
        return [i for i in items if i.get("vehicle_id") == vehicle_id]

    def get_total_tolls(self, vehicle_id: str) -> float:
        """Get total toll costs for a vehicle."""
        items = self.list_unbound()
        return sum(r.get("amount", 0) for r in items if r.get("vehicle_id") == vehicle_id)

    def add_transponder(self, record_id: str, transponder_id: str) -> dict:
        """Add a transponder to a toll record."""
        from .utils import current_timestamp

        with self._guarded_write("add_transponder", record_id) as items:
            record = next((r for r in items if r["id"] == record_id), None)
            if not record:
                raise NotFoundError(f"Record {record_id} not found")
            record["transponder_id"] = transponder_id
            record["updated_at"] = current_timestamp()
        self._audit(
            "add_transponder",
            record_id,
            {"transponder_id": transponder_id},
        )
        return record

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

    def calculate_route_tolls(self, route_segments: list[dict]) -> dict:
        """Calculate total tolls for a route with multiple toll segments."""
        if not route_segments:
            raise ValidationError("Route segments cannot be empty")
        total_toll = 0.0
        segment_details = []
        for seg in route_segments:
            distance = seg.get("distance_miles", 0)
            rate = seg.get("toll_rate_per_mile", 0.15)
            flat_fee = seg.get("flat_fee", 0)
            toll = distance * rate + flat_fee
            total_toll += toll
            segment_details.append(
                {
                    "segment": seg.get("name", "unnamed"),
                    "distance": round(distance, 1),
                    "toll": round(toll, 2),
                }
            )
        return {
            "total_segments": len(segment_details),
            "total_toll": round(total_toll, 2),
            "avg_per_segment": round(total_toll / max(len(segment_details), 1), 2),
            "segments": segment_details,
        }

    def transponder_balance_check(self, transponder_id: str) -> dict:
        """Check transponder balance and usage statistics."""
        if len(transponder_id) > 50:
            raise ValidationError("transponder_id too long (max 50)")
        records = self.list_unbound()
        transponder_records = [r for r in records if r.get("transponder_id") == transponder_id]
        total_charges = sum(r.get("toll_amount", 0) for r in transponder_records)
        total_replenishments = sum(r.get("replenishment", 0) for r in transponder_records)
        balance = total_replenishments - total_charges
        return {
            "transponder_id": transponder_id,
            "total_transactions": len(transponder_records),
            "total_charges": round(total_charges, 2),
            "total_replenishments": round(total_replenishments, 2),
            "current_balance": round(balance, 2),
            "low_balance": balance < 25.0,
            "avg_charge": round(total_charges / max(len(transponder_records), 1), 2),
        }

    def toll_cost_comparison(
        self,
        route_a_tolls: float,
        route_a_distance: float,
        route_b_tolls: float,
        route_b_distance: float,
        fuel_cost_per_mile: float = 0.60,
    ) -> dict:
        """Compare total trip cost of two routes including tolls and fuel."""
        if route_a_distance <= 0 or route_b_distance <= 0:
            raise ValidationError("Distances must be positive")
        cost_a = route_a_tolls + route_a_distance * fuel_cost_per_mile
        cost_b = route_b_tolls + route_b_distance * fuel_cost_per_mile
        savings = abs(cost_a - cost_b)
        return {
            "route_a": {
                "tolls": round(route_a_tolls, 2),
                "fuel": round(route_a_distance * fuel_cost_per_mile, 2),
                "total": round(cost_a, 2),
            },
            "route_b": {
                "tolls": round(route_b_tolls, 2),
                "fuel": round(route_b_distance * fuel_cost_per_mile, 2),
                "total": round(cost_b, 2),
            },
            "cheaper_route": "A" if cost_a < cost_b else "B" if cost_b < cost_a else "equal",
            "savings": round(savings, 2),
        }

    def monthly_toll_report(self) -> dict:
        """Generate a monthly breakdown of toll expenses."""
        records = self.list_unbound()
        monthly: dict[str, float] = {}
        for r in records:
            month = r.get("created_at", "")[:7]
            if month:
                monthly[month] = monthly.get(month, 0) + r.get("toll_amount", 0)
        sorted_months = sorted(monthly.keys())
        values = [monthly[m] for m in sorted_months]
        avg = sum(values) / max(len(values), 1) if values else 0
        return {
            "total_months": len(sorted_months),
            "total_tolls": round(sum(values), 2),
            "avg_monthly": round(avg, 2),
            "max_month": sorted_months[values.index(max(values))] if values else None,
            "max_amount": round(max(values), 2) if values else 0,
            "monthly_data": {m: round(monthly[m], 2) for m in sorted_months[-12:]},
        }
