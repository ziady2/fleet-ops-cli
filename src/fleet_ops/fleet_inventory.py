"""Manager for fleet assets operations."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .validators import sanitize_text


class FleetInventoryManager(BaseManager):
    """Manage fleet assets."""

    COLLECTION_NAME = "fleet_assets"

    def _validate_data(self, data: dict) -> None:
        """Validate input data before creation."""
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {
            "acquisition_date",
            "asset_tag",
            "asset_type",
            "description",
        }
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("asset_tag", "")) > 50:
            raise ValidationError("asset_tag too long (max 50)")
        if len(data.get("asset_type", "")) > 100:
            raise ValidationError("asset_type too long (max 100)")
        if len(data.get("description", "")) > 500:
            raise ValidationError("description too long (max 500)")
        if len(data.get("location", "")) > 200:
            raise ValidationError("location too long (max 200)")
        if len(data.get("condition", "")) > 50:
            raise ValidationError("condition too long (max 50)")
        if len(data.get("serial_number", "")) > 100:
            raise ValidationError("serial_number too long (max 100)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        """Return fields allowed in update()."""
        return {
            "acquisition_cost",
            "acquisition_date",
            "asset_tag",
            "asset_type",
            "assigned_to",
            "condition",
            "current_value",
            "description",
            "location",
            "notes",
            "serial_number",
            "tags",
            "warranty_expiry",
        }

    def assign_asset(self, asset_id: str, assignee: str) -> dict:
        """Assign an asset to a person or department."""
        from .utils import current_timestamp

        with self._guarded_write("assign_asset", asset_id) as items:
            asset = next((a for a in items if a["id"] == asset_id), None)
            if not asset:
                raise NotFoundError(f"Asset {asset_id} not found")
            asset["assigned_to"] = assignee
            asset["updated_at"] = current_timestamp()
        self._audit("assign_asset", asset_id, {"assignee": assignee})
        return asset

    def get_by_type(self, asset_type: str) -> list[dict]:
        """Get records by asset_type."""
        items = self.list_unbound()
        return [i for i in items if i.get("asset_type") == asset_type]

    def depreciate(self, asset_id: str, depreciation_rate: float) -> dict:
        """Apply depreciation to an asset."""
        if depreciation_rate < 0 or depreciation_rate > 1:
            raise ValidationError("Depreciation rate must be between 0 and 1")
        from .utils import current_timestamp

        with self._guarded_write("depreciate", asset_id) as items:
            asset = next((a for a in items if a["id"] == asset_id), None)
            if not asset:
                raise NotFoundError(f"Asset {asset_id} not found")
            current_val = asset.get("current_value", 0)
            asset["current_value"] = current_val * (1 - depreciation_rate)
            asset["updated_at"] = current_timestamp()
        self._audit(
            "depreciate",
            asset_id,
            {"depreciation_rate": depreciation_rate},
        )
        return asset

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

    def asset_valuation(self) -> dict:
        """Calculate total fleet asset valuation with depreciation."""
        records = self.list_unbound()
        total_purchase = sum(r.get("purchase_price", 0) for r in records)
        total_current = 0.0
        for r in records:
            purchase = r.get("purchase_price", 0)
            age = r.get("age_years", 0)
            rate = r.get("depreciation_rate", 0.15)
            current = purchase * ((1 - rate) ** age)
            total_current += current
        return {
            "total_assets": len(records),
            "total_purchase_value": round(total_purchase, 2),
            "total_current_value": round(total_current, 2),
            "total_depreciation": round(total_purchase - total_current, 2),
            "avg_asset_age": round(sum(r.get("age_years", 0) for r in records) / max(len(records), 1), 1),
            "avg_current_value": round(total_current / max(len(records), 1), 2),
        }

    def replacement_schedule(self, max_age_years: int = 10, max_mileage: float = 500000) -> list[dict]:
        """Identify vehicles due for replacement based on age and mileage."""
        if max_age_years <= 0:
            raise ValidationError("Max age must be positive")
        records = self.list_unbound()
        due = []
        for r in records:
            age = r.get("age_years", 0)
            mileage = r.get("mileage", 0)
            age_pct = age / max_age_years * 100
            mileage_pct = mileage / max_mileage * 100
            urgency = max(age_pct, mileage_pct)
            if urgency >= 80:
                due.append(
                    {
                        "id": r["id"],
                        "age_years": age,
                        "mileage": mileage,
                        "age_pct": round(age_pct, 1),
                        "mileage_pct": round(mileage_pct, 1),
                        "urgency_score": round(urgency, 1),
                        "priority": "immediate" if urgency >= 100 else "soon",
                    }
                )
        return sorted(due, key=lambda x: x["urgency_score"], reverse=True)

    def utilization_report(self) -> dict:
        """Report on fleet inventory utilization rates."""
        records = self.list_unbound()
        active = sum(1 for r in records if r.get("status") == "active")
        idle = sum(1 for r in records if r.get("status") == "idle")
        maintenance = sum(1 for r in records if r.get("status") == "maintenance")
        retired = sum(1 for r in records if r.get("status") == "retired")
        return {
            "total_fleet": len(records),
            "active": active,
            "idle": idle,
            "in_maintenance": maintenance,
            "retired": retired,
            "utilization_rate": round(active / max(len(records), 1) * 100, 1),
            "idle_cost_estimate": round(idle * 150 * 30, 2),
        }
