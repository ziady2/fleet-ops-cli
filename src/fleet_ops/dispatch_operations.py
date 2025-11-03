"""Manager for dispatch orders operations."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .validators import sanitize_text


class DispatchOperationsManager(BaseManager):
    """Manage dispatch orders."""

    COLLECTION_NAME = "dispatch_orders"

    def _validate_data(self, data: dict) -> None:
        """Validate input data before creation."""
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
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

    def calculate_priority_score(self, dispatch_id: str) -> dict:
        """Calculate a dispatch priority score based on urgency, deadline, and distance."""
        records = self.list_unbound()
        record = next((r for r in records if r["id"] == dispatch_id), None)
        if not record:
            raise NotFoundError(f"Dispatch {dispatch_id} not found")
        urgency_weights = {"critical": 100, "high": 75, "medium": 50, "low": 25}
        urgency = record.get("urgency", "medium")
        urgency_score = urgency_weights.get(urgency, 50)
        distance = record.get("distance", 0)
        distance_penalty = min(distance * 0.1, 30)
        from datetime import datetime

        deadline = record.get("deadline", "")
        time_score: float = 50
        if deadline:
            try:
                dl = datetime.fromisoformat(deadline.replace("Z", "+00:00"))
                now = datetime.utcnow()
                hours_left = max(0, (dl - now).total_seconds() / 3600)
                time_score = max(0, 100 - hours_left * 2)
            except (ValueError, AttributeError):
                pass
        final_score = urgency_score * 0.4 + time_score * 0.35 + (100 - distance_penalty) * 0.25
        return {
            "dispatch_id": dispatch_id,
            "urgency_score": urgency_score,
            "time_score": round(time_score, 1),
            "distance_penalty": round(distance_penalty, 1),
            "priority_score": round(final_score, 1),
            "priority_rank": (
                "critical"
                if final_score > 80
                else "high" if final_score > 60 else "medium" if final_score > 40 else "low"
            ),
        }

    def driver_assignment_score(self, dispatch_id: str, driver_location_lat: float, driver_location_lon: float) -> dict:
        """Score a driver's suitability for a dispatch based on proximity."""
        import math

        records = self.list_unbound()
        record = next((r for r in records if r["id"] == dispatch_id), None)
        if not record:
            raise NotFoundError(f"Dispatch {dispatch_id} not found")
        pickup_lat = record.get("pickup_lat", 0)
        pickup_lon = record.get("pickup_lon", 0)
        lat1 = math.radians(driver_location_lat)
        lon1 = math.radians(driver_location_lon)
        lat2 = math.radians(pickup_lat)
        lon2 = math.radians(pickup_lon)
        dlat = lat2 - lat1
        dlon = lon2 - lon1
        a = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
        distance_km = 6371.0 * c
        proximity_score = max(0, 100 - distance_km * 0.5)
        return {
            "dispatch_id": dispatch_id,
            "distance_km": round(distance_km, 2),
            "proximity_score": round(proximity_score, 1),
            "eta_minutes": round(distance_km / 1.0 * 60 / 80, 0),
            "recommended": proximity_score > 50,
        }

    def workload_balance(self) -> dict:
        """Analyze dispatch workload balance across drivers."""
        records = self.list_unbound()
        driver_loads: dict[str, int] = {}
        for r in records:
            did = r.get("assigned_driver", "")
            if did:
                driver_loads[did] = driver_loads.get(did, 0) + 1
        if not driver_loads:
            return {"status": "no_dispatches"}
        loads = list(driver_loads.values())
        avg = sum(loads) / len(loads)
        variance = sum((x - avg) ** 2 for x in loads) / len(loads)
        std = variance**0.5
        overloaded = {k: v for k, v in driver_loads.items() if v > avg + std}
        underloaded = {k: v for k, v in driver_loads.items() if v < avg - std}
        return {
            "total_dispatches": len(records),
            "active_drivers": len(driver_loads),
            "avg_per_driver": round(avg, 1),
            "std_deviation": round(std, 1),
            "balance_score": round(max(0, 100 - std * 10), 1),
            "overloaded_drivers": len(overloaded),
            "underloaded_drivers": len(underloaded),
        }
