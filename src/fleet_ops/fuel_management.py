"""Manager for fuel records operations."""

from .base_manager import BaseManager
from .constants import SUPPORTED_FUEL_TYPES
from .exceptions import NotFoundError, ValidationError
from .validators import sanitize_text


class FuelManagementManager(BaseManager):
    """Manage fuel records."""

    COLLECTION_NAME = "fuel_records"

    def _validate_data(self, data: dict) -> None:
        """Validate input data before creation."""
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"cost", "fuel_type", "quantity_liters", "vehicle_id"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("station", "")) > 200:
            raise ValidationError("station too long (max 200)")
        if len(data.get("receipt_number", "")) > 100:
            raise ValidationError("receipt_number too long (max 100)")
        if len(data.get("fuel_type", "")) > 50:
            raise ValidationError("fuel_type too long (max 50)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")
        if len(data.get("currency", "")) > 10:
            raise ValidationError("currency too long (max 10)")

    def _allowed_fields(self) -> set[str]:
        """Return fields allowed in update()."""
        return {
            "cost",
            "currency",
            "driver_id",
            "fuel_type",
            "notes",
            "odometer_reading",
            "price_per_liter",
            "quantity_liters",
            "receipt_number",
            "station",
            "tags",
            "vehicle_id",
        }

    def get_by_vehicle(self, vehicle_id: str) -> list[dict]:
        """Get records by vehicle_id."""
        items = self.list_unbound()
        return [i for i in items if i.get("vehicle_id") == vehicle_id]

    def get_by_fuel_type(self, fuel_type: str, strict: bool = False) -> list[dict]:
        """Get fuel records by fuel type."""
        if strict and fuel_type not in SUPPORTED_FUEL_TYPES:
            raise ValidationError(f"Unknown fuel_type: {fuel_type}. Valid: {SUPPORTED_FUEL_TYPES}")
        items = self.list_unbound()
        return [r for r in items if r.get("fuel_type") == fuel_type]

    def get_total_cost(self, vehicle_id: str) -> float:
        """Get total fuel cost for a vehicle."""
        items = self.list_unbound()
        return sum(r.get("cost", 0) for r in items if r.get("vehicle_id") == vehicle_id)

    def add_receipt(self, record_id: str, receipt_number: str) -> dict:
        """Add a receipt number to a fuel record."""
        from .utils import current_timestamp

        with self._guarded_write("add_receipt", record_id) as items:
            record = next((r for r in items if r["id"] == record_id), None)
            if not record:
                raise NotFoundError(f"Record {record_id} not found")
            record["receipt_number"] = receipt_number
            record["updated_at"] = current_timestamp()
        self._audit("add_receipt", record_id, {"receipt_number": receipt_number})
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

    def cost_per_mile(self, vehicle_id: str) -> dict:
        """Calculate fuel cost per mile for a vehicle."""
        if len(vehicle_id) > 50:
            raise ValidationError("vehicle_id too long (max 50)")
        records = self.list_unbound()
        vehicle_records = [r for r in records if r.get("vehicle_id") == vehicle_id]
        total_cost = sum(r.get("total_cost", 0) for r in vehicle_records)
        total_miles = sum(r.get("miles_driven", 0) for r in vehicle_records)
        total_gallons = sum(r.get("gallons", 0) for r in vehicle_records)
        return {
            "vehicle_id": vehicle_id,
            "total_cost": round(total_cost, 2),
            "total_miles": round(total_miles, 1),
            "total_gallons": round(total_gallons, 2),
            "cost_per_mile": round(total_cost / max(total_miles, 1), 4),
            "mpg": round(total_miles / max(total_gallons, 1), 2),
            "cost_per_gallon_avg": round(total_cost / max(total_gallons, 1), 2),
            "records_analyzed": len(vehicle_records),
        }

    def detect_consumption_anomaly(self, vehicle_id: str, threshold: float = 2.0) -> list[dict]:
        """Detect fuel consumption anomalies exceeding threshold std deviations."""
        if threshold <= 0:
            raise ValidationError("Threshold must be positive")
        records = self.list_unbound()
        vehicle_records = [r for r in records if r.get("vehicle_id") == vehicle_id]
        mpgs = []
        for r in vehicle_records:
            miles = r.get("miles_driven", 0)
            gallons = r.get("gallons", 0)
            if gallons > 0 and miles > 0:
                mpgs.append({"id": r["id"], "mpg": miles / gallons})
        if len(mpgs) < 3:
            return []
        avg = sum(m["mpg"] for m in mpgs) / len(mpgs)
        variance = sum((m["mpg"] - avg) ** 2 for m in mpgs) / len(mpgs)
        std = variance**0.5
        anomalies = []
        for m in mpgs:
            deviation = abs(m["mpg"] - avg) / max(std, 0.01)
            if deviation > threshold:
                anomalies.append(
                    {
                        "record_id": m["id"],
                        "mpg": round(m["mpg"], 2),
                        "fleet_avg_mpg": round(avg, 2),
                        "std_deviations": round(deviation, 2),
                        "type": "high" if m["mpg"] > avg else "low",
                    }
                )
        return anomalies

    def tank_level_forecast(self, vehicle_id: str, tank_capacity: float, current_level_pct: float) -> dict:
        """Forecast when a vehicle will need refueling based on consumption rate."""
        if tank_capacity <= 0:
            raise ValidationError("Tank capacity must be positive")
        if current_level_pct < 0 or current_level_pct > 100:
            raise ValidationError("Current level must be between 0 and 100")
        records = self.list_unbound()
        vehicle_records = [r for r in records if r.get("vehicle_id") == vehicle_id]
        total_gallons = sum(r.get("gallons", 0) for r in vehicle_records)
        total_miles = sum(r.get("miles_driven", 0) for r in vehicle_records)
        if total_miles == 0 or not vehicle_records:
            return {"vehicle_id": vehicle_id, "status": "insufficient_data"}
        consumption_rate = total_gallons / total_miles
        current_gallons = tank_capacity * current_level_pct / 100
        refuel_threshold = tank_capacity * 0.15
        remaining_gallons = current_gallons - refuel_threshold
        miles_until_refuel = remaining_gallons / max(consumption_rate, 0.001)
        avg_daily_miles = total_miles / max(len(vehicle_records), 1)
        days_until_refuel = miles_until_refuel / max(avg_daily_miles, 1)
        return {
            "vehicle_id": vehicle_id,
            "tank_capacity": tank_capacity,
            "current_gallons": round(current_gallons, 2),
            "consumption_rate_gpm": round(consumption_rate, 4),
            "miles_until_refuel": round(max(0, miles_until_refuel), 1),
            "estimated_days": round(max(0, days_until_refuel), 1),
            "urgency": "critical" if days_until_refuel < 1 else "soon" if days_until_refuel < 3 else "ok",
        }

    def fleet_fuel_summary(self) -> dict:
        """Generate fleet-wide fuel cost and efficiency summary."""
        records = self.list_unbound()
        total_cost = sum(r.get("total_cost", 0) for r in records)
        total_gallons = sum(r.get("gallons", 0) for r in records)
        total_miles = sum(r.get("miles_driven", 0) for r in records)
        by_fuel_type: dict[str, dict] = {}
        for r in records:
            ft = r.get("fuel_type", "unknown")
            if ft not in by_fuel_type:
                by_fuel_type[ft] = {"cost": 0.0, "gallons": 0.0, "records": 0}
            by_fuel_type[ft]["cost"] += r.get("total_cost", 0)
            by_fuel_type[ft]["gallons"] += r.get("gallons", 0)
            by_fuel_type[ft]["records"] += 1
        return {
            "total_records": len(records),
            "total_cost": round(total_cost, 2),
            "total_gallons": round(total_gallons, 2),
            "total_miles": round(total_miles, 1),
            "fleet_mpg": round(total_miles / max(total_gallons, 1), 2),
            "avg_cost_per_gallon": round(total_cost / max(total_gallons, 1), 2),
            "by_fuel_type": {
                k: {"cost": round(v["cost"], 2), "gallons": round(v["gallons"], 2)} for k, v in by_fuel_type.items()
            },
        }
