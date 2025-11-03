"""Manager for customs records operations."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .validators import sanitize_text


class CustomsClearanceManager(BaseManager):
    """Manage customs records."""

    COLLECTION_NAME = "customs_records"

    def _validate_data(self, data: dict) -> None:
        """Validate input data before creation."""
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {
            "cargo_id",
            "declaration_number",
            "destination_country",
            "origin_country",
        }
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("declaration_number", "")) > 100:
            raise ValidationError("declaration_number too long (max 100)")
        if len(data.get("origin_country", "")) > 100:
            raise ValidationError("origin_country too long (max 100)")
        if len(data.get("destination_country", "")) > 100:
            raise ValidationError("destination_country too long (max 100)")
        if len(data.get("customs_broker", "")) > 200:
            raise ValidationError("customs_broker too long (max 200)")
        if len(data.get("hs_code", "")) > 20:
            raise ValidationError("hs_code too long (max 20)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        """Return fields allowed in update()."""
        return {
            "cargo_id",
            "clearance_status",
            "customs_broker",
            "declaration_number",
            "declared_value",
            "destination_country",
            "document_references",
            "duty_amount",
            "hs_code",
            "inspection_required",
            "notes",
            "origin_country",
            "tags",
        }

    def update_clearance_status(self, record_id: str, new_status: str) -> dict:
        """Update the status of a record."""
        from .utils import current_timestamp

        with self._guarded_write("update_clearance_status", record_id) as items:
            record = next((r for r in items if r["id"] == record_id), None)
            if not record:
                raise NotFoundError(f"Record {record_id} not found")
            record["clearance_status"] = new_status
            record["updated_at"] = current_timestamp()
        self._audit("update_clearance_status", record_id, {"new_status": new_status})
        return record

    def get_by_cargo(self, cargo_id: str) -> list[dict]:
        """Get records by cargo_id."""
        items = self.list_unbound()
        return [i for i in items if i.get("cargo_id") == cargo_id]

    def get_pending_clearances(self) -> list[dict]:
        """Get all pending customs clearances."""
        items = self.list_unbound()
        return [r for r in items if r.get("clearance_status") == "pending"]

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

    def calculate_duties(self, shipment_id: str, duty_rate: float = 0.05) -> dict:
        """Calculate import duties based on declared value and HS code rate."""
        if duty_rate < 0 or duty_rate > 1:
            raise ValidationError("Duty rate must be between 0 and 1")
        records = self.list_unbound()
        record = next((r for r in records if r["id"] == shipment_id), None)
        if not record:
            raise NotFoundError(f"Shipment {shipment_id} not found")
        declared_value = record.get("declared_value", 0)
        duty = declared_value * duty_rate
        processing_fee = max(25.0, declared_value * 0.003464)
        merchandise_fee = min(declared_value * 0.00125, 538.40)
        total = duty + processing_fee + merchandise_fee
        return {
            "shipment_id": shipment_id,
            "declared_value": round(declared_value, 2),
            "duty_rate": duty_rate,
            "duty_amount": round(duty, 2),
            "processing_fee": round(processing_fee, 2),
            "merchandise_fee": round(merchandise_fee, 2),
            "total_charges": round(total, 2),
            "effective_rate": round(total / max(declared_value, 1) * 100, 2),
        }

    def clearance_time_estimate(self, shipment_type: str, documentation_complete: bool) -> dict:
        """Estimate customs clearance processing time."""
        base_times = {"standard": 48, "expedited": 24, "express": 8, "priority": 4}
        if shipment_type not in base_times:
            raise ValidationError(f"Unknown shipment type: {shipment_type}")
        base = base_times[shipment_type]
        if not documentation_complete:
            base += 72
        inspection_risk = 0.15
        avg_inspection_hours = 24
        expected = base + inspection_risk * avg_inspection_hours
        return {
            "shipment_type": shipment_type,
            "documentation_complete": documentation_complete,
            "base_hours": base,
            "inspection_probability": round(inspection_risk * 100, 1),
            "expected_hours": round(expected, 1),
            "expected_days": round(expected / 24, 1),
            "best_case_hours": base,
            "worst_case_hours": base + avg_inspection_hours,
        }

    def trade_compliance_check(self, country_of_origin: str, restricted_countries: list[str]) -> dict:
        """Check if the country of origin has trade restrictions."""
        if len(country_of_origin) > 50:
            raise ValidationError("country_of_origin too long (max 50)")
        is_restricted = country_of_origin in restricted_countries
        return {
            "country_of_origin": country_of_origin,
            "restricted": is_restricted,
            "action_required": "deny" if is_restricted else "proceed",
            "restricted_countries_checked": len(restricted_countries),
        }
