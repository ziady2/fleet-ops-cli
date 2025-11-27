"""Manager for fleet assets operations."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError


class FleetInventoryManager(BaseManager):
    """Manage fleet assets."""

    COLLECTION_NAME = "fleet_assets"

    def _validate_data(self, data: dict) -> None:
        """Validate input data before creation."""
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
