"""Manager for telematics data operations."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .validators import sanitize_text


class TelematicsManager(BaseManager):
    """Manage telematics data."""

    COLLECTION_NAME = "telematics_data"

    def _validate_data(self, data: dict) -> None:
        """Validate input data before creation."""
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"data_type", "device_id", "timestamp", "vehicle_id"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("device_id", "")) > 100:
            raise ValidationError("device_id too long (max 100)")
        if len(data.get("data_type", "")) > 50:
            raise ValidationError("data_type too long (max 50)")
        if len(data.get("diagnostic_codes", "")) > 500:
            raise ValidationError("diagnostic_codes too long (max 500)")
        if len(data.get("firmware_version", "")) > 50:
            raise ValidationError("firmware_version too long (max 50)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        """Return fields allowed in update()."""
        return {
            "battery_voltage",
            "data_type",
            "device_id",
            "diagnostic_codes",
            "engine_rpm",
            "firmware_version",
            "fuel_level",
            "notes",
            "signal_strength",
            "speed_kmh",
            "tags",
            "timestamp",
            "vehicle_id",
        }

    def get_by_vehicle(self, vehicle_id: str) -> list[dict]:
        """Get records by vehicle_id."""
        items = self.list_unbound()
        return [i for i in items if i.get("vehicle_id") == vehicle_id]

    def get_by_device(self, device_id: str) -> list[dict]:
        """Get records by device_id."""
        items = self.list_unbound()
        return [i for i in items if i.get("device_id") == device_id]

    def get_diagnostics(self, vehicle_id: str) -> list[dict]:
        """Get diagnostic records for a vehicle."""
        items = self.list_unbound()
        return [t for t in items if t.get("vehicle_id") == vehicle_id and t.get("diagnostic_codes")]

    def update_firmware(self, record_id: str, firmware_version: str) -> dict:
        """Update the firmware version for a telematics device record."""
        from .utils import current_timestamp

        if len(firmware_version) > 50:
            raise ValidationError("firmware_version too long (max 50)")
        with self._guarded_write("update_firmware", record_id) as items:
            record = next((r for r in items if r["id"] == record_id), None)
            if not record:
                raise NotFoundError(f"Telematics record {record_id} not found")
            record["firmware_version"] = firmware_version
            record["updated_at"] = current_timestamp()
        self._audit("update_firmware", record_id, {"firmware_version": firmware_version})
        return record

    def record_diagnostic(self, record_id: str, diagnostic_codes: str) -> dict:
        """Record diagnostic codes for a telematics entry."""
        from .utils import current_timestamp

        if len(diagnostic_codes) > 500:
            raise ValidationError("diagnostic_codes too long (max 500)")
        with self._guarded_write("record_diagnostic", record_id) as items:
            record = next((r for r in items if r["id"] == record_id), None)
            if not record:
                raise NotFoundError(f"Telematics record {record_id} not found")
            record["diagnostic_codes"] = diagnostic_codes
            record["updated_at"] = current_timestamp()
        self._audit("record_diagnostic", record_id, {"diagnostic_codes": diagnostic_codes})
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

    def harsh_event_analysis(self, vehicle_id: str) -> dict:
        """Analyze harsh driving events (braking, acceleration, cornering)."""
        records = self.list_unbound()
        vehicle_records = [r for r in records if r.get("vehicle_id") == vehicle_id]
        events = {"harsh_brake": 0, "harsh_accel": 0, "harsh_corner": 0, "over_speed": 0}
        for r in vehicle_records:
            for event_type in events:
                events[event_type] += r.get(event_type, 0)
        total_events = sum(events.values())
        total_miles = sum(r.get("miles_driven", 0) for r in vehicle_records)
        events_per_100mi = total_events / max(total_miles, 1) * 100
        return {
            "vehicle_id": vehicle_id,
            "total_records": len(vehicle_records),
            "total_harsh_events": total_events,
            "events_per_100_miles": round(events_per_100mi, 2),
            "breakdown": events,
            "driver_score": round(max(0, 100 - events_per_100mi * 5), 1),
            "risk_level": "high" if events_per_100mi > 10 else "medium" if events_per_100mi > 5 else "low",
        }

    def engine_health_indicator(self, vehicle_id: str) -> dict:
        """Assess engine health based on telematics data."""
        records = self.list_unbound()
        vehicle_records = [r for r in records if r.get("vehicle_id") == vehicle_id]
        if not vehicle_records:
            return {"vehicle_id": vehicle_id, "status": "no_data"}
        dtc_count = sum(r.get("dtc_count", 0) for r in vehicle_records)
        avg_coolant_temp = sum(r.get("coolant_temp_f", 200) for r in vehicle_records) / len(vehicle_records)
        avg_oil_pressure = sum(r.get("oil_pressure_psi", 40) for r in vehicle_records) / len(vehicle_records)
        avg_rpm = sum(r.get("avg_rpm", 1500) for r in vehicle_records) / len(vehicle_records)
        health_score = 100
        if dtc_count > 0:
            health_score -= min(dtc_count * 10, 40)
        if avg_coolant_temp > 230:
            health_score -= 20
        if avg_oil_pressure < 25:
            health_score -= 20
        if avg_rpm > 2500:
            health_score -= 10
        return {
            "vehicle_id": vehicle_id,
            "health_score": round(max(0, health_score), 1),
            "dtc_count": dtc_count,
            "avg_coolant_temp": round(avg_coolant_temp, 1),
            "avg_oil_pressure": round(avg_oil_pressure, 1),
            "avg_rpm": round(avg_rpm, 0),
            "maintenance_recommended": health_score < 60,
            "condition": "good" if health_score >= 80 else "fair" if health_score >= 50 else "poor",
        }

    def fuel_efficiency_by_speed(self, vehicle_id: str) -> dict:
        """Analyze how speed affects fuel efficiency."""
        records = self.list_unbound()
        vehicle_records = [r for r in records if r.get("vehicle_id") == vehicle_id]
        speed_buckets: dict[str, dict] = {}
        for r in vehicle_records:
            speed = r.get("avg_speed", 0)
            mpg = r.get("fuel_efficiency", 0)
            if speed > 0 and mpg > 0:
                bucket = f"{int(speed // 10) * 10}-{int(speed // 10) * 10 + 9}"
                if bucket not in speed_buckets:
                    speed_buckets[bucket] = {"total_mpg": 0.0, "count": 0}
                speed_buckets[bucket]["total_mpg"] += mpg
                speed_buckets[bucket]["count"] += 1
        result = {}
        for bucket, data in sorted(speed_buckets.items()):
            result[bucket] = round(data["total_mpg"] / data["count"], 2)
        optimal = max(result.items(), key=lambda x: x[1]) if result else ("unknown", 0)
        return {
            "vehicle_id": vehicle_id,
            "speed_vs_mpg": result,
            "optimal_speed_range": optimal[0],
            "best_mpg": optimal[1],
        }
