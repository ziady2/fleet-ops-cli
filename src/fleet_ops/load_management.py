"""Manager for loads operations."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .validators import sanitize_text


class LoadManagementManager(BaseManager):
    """Manage loads."""

    COLLECTION_NAME = "loads"

    def _validate_data(self, data: dict) -> None:
        """Validate input data before creation."""
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"cargo_type", "load_number", "vehicle_id", "weight_kg"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("load_number", "")) > 100:
            raise ValidationError("load_number too long (max 100)")
        if len(data.get("cargo_type", "")) > 100:
            raise ValidationError("cargo_type too long (max 100)")
        if len(data.get("pickup_location", "")) > 200:
            raise ValidationError("pickup_location too long (max 200)")
        if len(data.get("delivery_location", "")) > 200:
            raise ValidationError("delivery_location too long (max 200)")
        if len(data.get("special_handling", "")) > 200:
            raise ValidationError("special_handling too long (max 200)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        """Return fields allowed in update()."""
        return {
            "cargo_type",
            "delivery_date",
            "delivery_location",
            "load_number",
            "notes",
            "pickup_date",
            "pickup_location",
            "special_handling",
            "tags",
            "temperature_required",
            "vehicle_id",
            "volume_m3",
            "weight_kg",
        }

    def assign_vehicle(self, load_id: str, vehicle_id: str) -> dict:
        """Assign a vehicle to a load."""
        from .utils import current_timestamp

        with self._guarded_write("assign_vehicle", load_id) as items:
            load_item = next((i for i in items if i["id"] == load_id), None)
            if not load_item:
                raise NotFoundError(f"Load {load_id} not found")
            load_item["vehicle_id"] = vehicle_id
            load_item["updated_at"] = current_timestamp()
        self._audit("assign_vehicle", load_id, {"vehicle_id": vehicle_id})
        return load_item

    def get_by_vehicle(self, vehicle_id: str) -> list[dict]:
        """Get records by vehicle_id."""
        items = self.list_unbound()
        return [i for i in items if i.get("vehicle_id") == vehicle_id]

    def get_overweight_loads(self, max_weight: float) -> list[dict]:
        """Get loads exceeding the given weight."""
        items = self.list_unbound()
        return [l_item for l_item in items if l_item.get("weight_kg", 0) > max_weight]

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

    def calculate_load_factor(self, load_id: str) -> dict:
        """Calculate load factor (actual weight vs capacity) for a shipment."""
        records = self.list_unbound()
        record = next((r for r in records if r["id"] == load_id), None)
        if not record:
            raise NotFoundError(f"Load {load_id} not found")
        actual = record.get("actual_weight", 0)
        capacity = record.get("max_capacity", 1)
        volume_used = record.get("volume_used", 0)
        volume_capacity = record.get("volume_capacity", 1)
        weight_factor = actual / max(capacity, 1) * 100
        volume_factor = volume_used / max(volume_capacity, 1) * 100
        effective_factor = max(weight_factor, volume_factor)
        return {
            "load_id": load_id,
            "weight_factor": round(weight_factor, 1),
            "volume_factor": round(volume_factor, 1),
            "effective_load_factor": round(effective_factor, 1),
            "remaining_weight": round(max(0, capacity - actual), 1),
            "remaining_volume": round(max(0, volume_capacity - volume_used), 1),
            "status": (
                "overloaded"
                if effective_factor > 100
                else "full" if effective_factor > 95 else "optimal" if effective_factor > 70 else "underutilized"
            ),
        }

    def consolidation_opportunities(self) -> list[dict]:
        """Find loads that can be consolidated for better efficiency."""
        records = self.list_unbound()
        underutilized = [
            r
            for r in records
            if r.get("actual_weight", 0) < r.get("max_capacity", 1) * 0.5 and not r.get("consolidated")
        ]
        opportunities = []
        for i, load1 in enumerate(underutilized):
            for load2 in underutilized[i + 1 :]:
                dest1 = load1.get("destination", "")
                dest2 = load2.get("destination", "")
                if dest1 == dest2 and dest1:
                    combined = load1.get("actual_weight", 0) + load2.get("actual_weight", 0)
                    capacity = max(load1.get("max_capacity", 1), load2.get("max_capacity", 1))
                    if combined <= capacity:
                        savings = load2.get("shipping_cost", 0)
                        opportunities.append(
                            {
                                "load_1": load1["id"],
                                "load_2": load2["id"],
                                "destination": dest1,
                                "combined_weight": round(combined, 1),
                                "capacity": capacity,
                                "utilization": round(combined / capacity * 100, 1),
                                "estimated_savings": round(savings, 2),
                            }
                        )
        return sorted(opportunities, key=lambda x: x["estimated_savings"], reverse=True)[:10]

    def weight_distribution_analysis(self) -> dict:
        """Analyze weight distribution across all active loads."""
        records = self.list_unbound()
        weights = [r.get("actual_weight", 0) for r in records if r.get("actual_weight", 0) > 0]
        if not weights:
            return {"status": "no_data"}
        avg = sum(weights) / len(weights)
        variance = sum((w - avg) ** 2 for w in weights) / len(weights)
        std = variance**0.5
        return {
            "total_loads": len(weights),
            "avg_weight": round(avg, 1),
            "min_weight": round(min(weights), 1),
            "max_weight": round(max(weights), 1),
            "std_deviation": round(std, 1),
            "light_loads": sum(1 for w in weights if w < avg - std),
            "heavy_loads": sum(1 for w in weights if w > avg + std),
            "normal_loads": sum(1 for w in weights if avg - std <= w <= avg + std),
        }
