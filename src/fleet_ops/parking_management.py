"""Domain manager for parking records."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp, parse_date
from .validators import sanitize_text


class ParkingManagementManager(BaseManager):
    """Manager for parking records operations."""

    COLLECTION_NAME = "parking_records"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"spot_number", "vehicle_id", "lot_id"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(str(data.get("vehicle_id", ""))) > 50:
            raise ValidationError("vehicle_id too long (max 50)")
        if len(str(data.get("lot_id", ""))) > 50:
            raise ValidationError("lot_id too long (max 50)")
        if len(str(data.get("spot_number", ""))) > 20:
            raise ValidationError("spot_number too long (max 20)")
        if len(str(data.get("spot_type", ""))) > 30:
            raise ValidationError("spot_type too long (max 30)")
        if len(str(data.get("notes", ""))) > 500:
            raise ValidationError("notes too long (max 500)")
        if len(str(data.get("reservation_id", ""))) > 50:
            raise ValidationError("reservation_id too long (max 50)")

    def _allowed_fields(self) -> set[str]:
        return {"vehicle_id", "reservation_id", "notes", "hourly_rate", "lot_id", "spot_number", "spot_type"}

    def check_in(self, record_id: str) -> dict:
        """Check in a vehicle to a parking spot."""
        with self._guarded_write("check_in", record_id) as items:
            record = next((r for r in items if r["id"] == record_id), None)
            if not record:
                raise NotFoundError(f"Record {record_id} not found")
            if record.get("checked_in"):
                raise ValidationError("Vehicle already checked in")
            record["checked_in"] = True
            record["check_in_time"] = current_timestamp()
            record["updated_at"] = current_timestamp()
        self._audit("check_in", record_id, {"vehicle": record.get("vehicle_id")})
        return record

    def check_out(self, record_id: str) -> dict:
        """Check out a vehicle and calculate parking charges."""
        with self._guarded_write("check_out", record_id) as items:
            record = next((r for r in items if r["id"] == record_id), None)
            if not record:
                raise NotFoundError(f"Record {record_id} not found")
            if not record.get("checked_in"):
                raise ValidationError("Vehicle not checked in")
            if record.get("checked_out"):
                raise ValidationError("Vehicle already checked out")
            check_in = parse_date(record["check_in_time"])
            check_out = parse_date(current_timestamp())
            duration_hours = max((check_out - check_in).total_seconds() / 3600, 0.5)
            hourly_rate = record.get("hourly_rate", 5.0)
            if duration_hours <= 1:
                charge = hourly_rate
            elif duration_hours <= 24:
                charge = duration_hours * hourly_rate
                daily_max = hourly_rate * 12
                charge = min(charge, daily_max)
            else:
                full_days = int(duration_hours // 24)
                remaining = duration_hours % 24
                daily_max = hourly_rate * 12
                charge = full_days * daily_max + min(remaining * hourly_rate, daily_max)
            record["checked_out"] = True
            record["check_out_time"] = current_timestamp()
            record["duration_hours"] = round(duration_hours, 2)
            record["charge"] = round(charge, 2)
            record["updated_at"] = current_timestamp()
        self._audit("check_out", record_id, {"duration": duration_hours, "charge": charge})
        return record

    def get_lot_occupancy(self, lot_id: str, total_spots: int) -> dict:
        """Get current occupancy stats for a parking lot."""
        if len(lot_id) > 50:
            raise ValidationError("lot_id too long (max 50)")
        if total_spots <= 0:
            raise ValidationError("total_spots must be positive")
        records = self.list_unbound()
        occupied = [
            r for r in records if r.get("lot_id") == lot_id and r.get("checked_in") and not r.get("checked_out")
        ]
        by_type: dict[str, int] = {}
        for r in occupied:
            st = r.get("spot_type", "standard")
            by_type[st] = by_type.get(st, 0) + 1
        available = total_spots - len(occupied)
        return {
            "lot_id": lot_id,
            "total_spots": total_spots,
            "occupied": len(occupied),
            "available": max(0, available),
            "occupancy_rate": round(len(occupied) / total_spots * 100, 1),
            "by_type": by_type,
        }

    def get_revenue_report(self, lot_id: str) -> dict:
        """Generate revenue report for a parking lot."""
        if len(lot_id) > 50:
            raise ValidationError("lot_id too long (max 50)")
        records = self.list_unbound()
        lot_records = [r for r in records if r.get("lot_id") == lot_id and r.get("checked_out")]
        total_revenue = sum(r.get("charge", 0) for r in lot_records)
        total_hours = sum(r.get("duration_hours", 0) for r in lot_records)
        avg_duration = total_hours / max(len(lot_records), 1)
        avg_charge = total_revenue / max(len(lot_records), 1)
        return {
            "lot_id": lot_id,
            "total_transactions": len(lot_records),
            "total_revenue": round(total_revenue, 2),
            "avg_duration_hours": round(avg_duration, 2),
            "avg_charge": round(avg_charge, 2),
            "revenue_per_hour": round(total_revenue / max(total_hours, 1), 2),
        }
