"""Fleet domain module: FleetPenaltyTrackerManager."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetPenaltyTrackerManager(BaseManager):
    """Manager for fleet penalty tracker operations."""

    COLLECTION_NAME = "fleet_penalty_tracker"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"amount", "issued_date", "penalty_type", "vehicle_id"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("vehicle_id", "")) > 50:
            raise ValidationError("vehicle_id too long (max 50)")
        if len(data.get("penalty_type", "")) > 100:
            raise ValidationError("penalty_type too long (max 100)")
        if len(data.get("jurisdiction", "")) > 100:
            raise ValidationError("jurisdiction too long (max 100)")
        if len(data.get("violation_code", "")) > 50:
            raise ValidationError("violation_code too long (max 50)")
        if len(data.get("driver_id", "")) > 50:
            raise ValidationError("driver_id too long (max 50)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        return {
            "amount",
            "contest_result",
            "contested",
            "demerit_points",
            "driver_id",
            "issued_date",
            "jurisdiction",
            "notes",
            "paid",
            "paid_date",
            "penalty_type",
            "tags",
            "vehicle_id",
            "violation_code",
        }

    def calculate_driver_penalty_total(self, driver_id: str) -> dict:
        """Total penalties and demerit points for a driver."""
        items = self.list_unbound()
        driver_penalties = [i for i in items if i.get("driver_id") == driver_id]
        total_amount = sum(p.get("amount", 0) for p in driver_penalties if isinstance(p.get("amount"), (int, float)))
        total_points = sum(
            p.get("demerit_points", 0) for p in driver_penalties if isinstance(p.get("demerit_points"), (int, float))
        )
        unpaid = [p for p in driver_penalties if not p.get("paid")]
        return {
            "driver_id": driver_id,
            "total_penalties": len(driver_penalties),
            "total_amount": round(total_amount, 2),
            "total_demerit_points": total_points,
            "unpaid_count": len(unpaid),
            "unpaid_amount": round(
                sum(p.get("amount", 0) for p in unpaid if isinstance(p.get("amount"), (int, float))), 2
            ),
        }

    def get_unpaid_penalties(self) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if not i.get("paid")]

    def get_penalties_by_type(self) -> dict[str, int]:
        items = self.list_unbound()
        type_counts: dict[str, int] = {}
        for item in items:
            pt = item.get("penalty_type", "unknown")
            type_counts[pt] = type_counts.get(pt, 0) + 1
        return type_counts

    def mark_paid(self, penalty_id: str, payment_date: str) -> dict:
        if len(payment_date) > 30:
            raise ValidationError("Payment date too long (max 30)")
        with self._guarded_write("mark_paid", penalty_id) as items:
            item = next((i for i in items if i["id"] == penalty_id), None)
            if not item:
                raise NotFoundError(f"Penalty {penalty_id} not found")
            item["paid"] = True
            item["paid_date"] = payment_date
            item["updated_at"] = current_timestamp()
        self._audit("mark_paid", penalty_id, {"payment_date": payment_date})
        return item
