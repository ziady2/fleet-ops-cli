"""Manager for tires operations."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .validators import sanitize_text


class TireManagementManager(BaseManager):
    """Manage tires."""

    COLLECTION_NAME = "tires"

    def _validate_data(self, data: dict) -> None:
        """Validate input data before creation."""
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"brand", "serial_number", "size", "vehicle_id"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("serial_number", "")) > 100:
            raise ValidationError("serial_number too long (max 100)")
        if len(data.get("brand", "")) > 100:
            raise ValidationError("brand too long (max 100)")
        if len(data.get("size", "")) > 20:
            raise ValidationError("size too long (max 20)")
        if len(data.get("position", "")) > 20:
            raise ValidationError("position too long (max 20)")
        if len(data.get("condition", "")) > 50:
            raise ValidationError("condition too long (max 50)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        """Return fields allowed in update()."""
        return {
            "brand",
            "condition",
            "install_date",
            "max_mileage",
            "mileage_at_install",
            "notes",
            "position",
            "pressure_psi",
            "retreadable",
            "serial_number",
            "size",
            "tags",
            "tread_depth_mm",
            "vehicle_id",
        }

    def update_tread_depth(self, tire_id: str, tread_depth: float) -> dict:
        """Update tire tread depth measurement."""
        if tread_depth < 0:
            raise ValidationError("Tread depth cannot be negative")
        from .utils import current_timestamp

        with self._guarded_write("update_tread_depth", tire_id) as items:
            tire = next((t for t in items if t["id"] == tire_id), None)
            if not tire:
                raise NotFoundError(f"Tire {tire_id} not found")
            tire["tread_depth_mm"] = tread_depth
            tire["updated_at"] = current_timestamp()
        self._audit(
            "update_tread_depth",
            tire_id,
            {"tread_depth": tread_depth},
        )
        return tire

    def get_by_vehicle(self, vehicle_id: str) -> list[dict]:
        """Get records by vehicle_id."""
        items = self.list_unbound()
        return [i for i in items if i.get("vehicle_id") == vehicle_id]

    def get_worn_tires(self, min_tread: float = 3.0) -> list[dict]:
        """Get tires with tread depth below threshold."""
        items = self.list_unbound()
        return [t for t in items if t.get("tread_depth_mm", 999) < min_tread]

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

    def tread_depth_check(self, tire_id: str, min_safe_depth: float = 4.0) -> dict:
        """Check tire tread depth against safety minimum (in 32nds of an inch)."""
        if min_safe_depth <= 0:
            raise ValidationError("Minimum safe depth must be positive")
        records = self.list_unbound()
        record = next((r for r in records if r["id"] == tire_id), None)
        if not record:
            raise NotFoundError(f"Tire {tire_id} not found")
        current_depth = record.get("tread_depth", 10.0)
        new_depth = 10.0
        wear_pct = (1 - current_depth / new_depth) * 100
        miles_remaining = max(0, (current_depth - min_safe_depth) / max(new_depth - min_safe_depth, 1) * 50000)
        return {
            "tire_id": tire_id,
            "current_depth": current_depth,
            "min_safe_depth": min_safe_depth,
            "wear_pct": round(wear_pct, 1),
            "miles_remaining_estimate": round(miles_remaining, 0),
            "safe": current_depth >= min_safe_depth,
            "action": (
                "replace"
                if current_depth < min_safe_depth
                else "monitor" if current_depth < min_safe_depth * 1.5 else "good"
            ),
        }

    def rotation_schedule(self, vehicle_id: str, rotation_interval_miles: float = 7500) -> dict:
        """Determine if tire rotation is needed based on mileage since last rotation."""
        if rotation_interval_miles <= 0:
            raise ValidationError("Rotation interval must be positive")
        records = self.list_unbound()
        vehicle_tires = [r for r in records if r.get("vehicle_id") == vehicle_id]
        if not vehicle_tires:
            return {"vehicle_id": vehicle_id, "status": "no_tires_found"}
        last_rotation = max((r.get("last_rotation_mileage", 0) for r in vehicle_tires), default=0)
        current_mileage = max((r.get("current_mileage", 0) for r in vehicle_tires), default=0)
        miles_since = current_mileage - last_rotation
        due = miles_since >= rotation_interval_miles
        return {
            "vehicle_id": vehicle_id,
            "tire_count": len(vehicle_tires),
            "last_rotation_mileage": last_rotation,
            "current_mileage": current_mileage,
            "miles_since_rotation": round(miles_since, 1),
            "rotation_interval": rotation_interval_miles,
            "rotation_due": due,
            "miles_until_due": round(max(0, rotation_interval_miles - miles_since), 1),
        }

    def tire_cost_analysis(self) -> dict:
        """Analyze tire costs across the fleet."""
        records = self.list_unbound()
        total_cost = sum(r.get("purchase_cost", 0) for r in records)
        total_miles = sum(r.get("miles_on_tire", 0) for r in records)
        brands: dict[str, dict] = {}
        for r in records:
            brand = r.get("brand", "unknown")
            if brand not in brands:
                brands[brand] = {"count": 0, "cost": 0.0, "miles": 0.0}
            brands[brand]["count"] += 1
            brands[brand]["cost"] += r.get("purchase_cost", 0)
            brands[brand]["miles"] += r.get("miles_on_tire", 0)
        brand_cpm = {}
        for b, data in brands.items():
            if data["miles"] > 0:
                brand_cpm[b] = round(data["cost"] / data["miles"], 4)
        return {
            "total_tires": len(records),
            "total_cost": round(total_cost, 2),
            "total_miles": round(total_miles, 0),
            "avg_cost_per_tire": round(total_cost / max(len(records), 1), 2),
            "cost_per_mile": round(total_cost / max(total_miles, 1), 4),
            "brand_cost_per_mile": brand_cpm,
            "best_value_brand": min(brand_cpm, key=lambda k: brand_cpm[k]) if brand_cpm else None,
        }
