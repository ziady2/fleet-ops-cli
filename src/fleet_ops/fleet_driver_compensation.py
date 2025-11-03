"""Fleet domain module: FleetDriverCompensationManager."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetDriverCompensationManager(BaseManager):
    """Manager for fleet driver compensation and payroll calculations."""

    COLLECTION_NAME = "fleet_driver_compensation"

    OVERTIME_MULTIPLIER = 1.5
    WEEKEND_MULTIPLIER = 2.0
    NIGHT_SHIFT_BONUS_PCT = 15.0

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"driver_id", "period", "base_hourly_rate", "regular_hours"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("driver_id", "")) > 50:
            raise ValidationError("driver_id too long (max 50)")
        if len(data.get("period", "")) > 20:
            raise ValidationError("period too long (max 20)")
        rate = data.get("base_hourly_rate", 0)
        if not isinstance(rate, (int, float)) or rate <= 0:
            raise ValidationError("base_hourly_rate must be positive")
        hours = data.get("regular_hours", 0)
        if not isinstance(hours, (int, float)) or hours < 0:
            raise ValidationError("regular_hours cannot be negative")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        return {
            "driver_id",
            "period",
            "base_hourly_rate",
            "regular_hours",
            "overtime_hours",
            "weekend_hours",
            "night_shift_hours",
            "per_km_rate",
            "total_km_driven",
            "per_delivery_rate",
            "deliveries_completed",
            "safety_bonus",
            "fuel_bonus",
            "deductions",
            "tax_rate_pct",
            "notes",
            "tags",
        }

    def calculate_compensation(self, record_id: str) -> dict:
        """Calculate total compensation with all components."""
        item = self.get(record_id)
        if not item:
            raise NotFoundError(f"Record {record_id} not found")
        base_rate = item.get("base_hourly_rate", 0)
        regular_hrs = item.get("regular_hours", 0)
        ot_hrs = item.get("overtime_hours", 0)
        weekend_hrs = item.get("weekend_hours", 0)
        night_hrs = item.get("night_shift_hours", 0)
        per_km = item.get("per_km_rate", 0)
        km_driven = item.get("total_km_driven", 0)
        per_delivery = item.get("per_delivery_rate", 0)
        deliveries = item.get("deliveries_completed", 0)
        safety_bonus = item.get("safety_bonus", 0)
        fuel_bonus = item.get("fuel_bonus", 0)
        deductions = item.get("deductions", 0)
        tax_rate = item.get("tax_rate_pct", 0)
        for name in [
            "base_rate",
            "regular_hrs",
            "ot_hrs",
            "weekend_hrs",
            "night_hrs",
            "per_km",
            "km_driven",
            "per_delivery",
            "deliveries",
            "safety_bonus",
            "fuel_bonus",
            "deductions",
            "tax_rate",
        ]:
            val = locals()[name]
            if not isinstance(val, (int, float)):
                locals()[name] = 0
        if not isinstance(base_rate, (int, float)):
            base_rate = 0
        if not isinstance(regular_hrs, (int, float)):
            regular_hrs = 0
        if not isinstance(ot_hrs, (int, float)):
            ot_hrs = 0
        if not isinstance(weekend_hrs, (int, float)):
            weekend_hrs = 0
        if not isinstance(night_hrs, (int, float)):
            night_hrs = 0
        if not isinstance(per_km, (int, float)):
            per_km = 0
        if not isinstance(km_driven, (int, float)):
            km_driven = 0
        if not isinstance(per_delivery, (int, float)):
            per_delivery = 0
        if not isinstance(deliveries, (int, float)):
            deliveries = 0
        if not isinstance(safety_bonus, (int, float)):
            safety_bonus = 0
        if not isinstance(fuel_bonus, (int, float)):
            fuel_bonus = 0
        if not isinstance(deductions, (int, float)):
            deductions = 0
        if not isinstance(tax_rate, (int, float)):
            tax_rate = 0
        regular_pay = base_rate * regular_hrs
        overtime_pay = base_rate * self.OVERTIME_MULTIPLIER * ot_hrs
        weekend_pay = base_rate * self.WEEKEND_MULTIPLIER * weekend_hrs
        night_bonus = base_rate * (self.NIGHT_SHIFT_BONUS_PCT / 100) * night_hrs
        mileage_pay = per_km * km_driven
        delivery_pay = per_delivery * deliveries
        gross_pay = (
            regular_pay
            + overtime_pay
            + weekend_pay
            + night_bonus
            + mileage_pay
            + delivery_pay
            + safety_bonus
            + fuel_bonus
        )
        tax_amount = gross_pay * (tax_rate / 100)
        net_pay = gross_pay - tax_amount - deductions
        total_hours = regular_hrs + ot_hrs + weekend_hrs + night_hrs
        effective_hourly = net_pay / total_hours if total_hours > 0 else 0.0
        return {
            "record_id": record_id,
            "regular_pay": round(regular_pay, 2),
            "overtime_pay": round(overtime_pay, 2),
            "weekend_pay": round(weekend_pay, 2),
            "night_shift_bonus": round(night_bonus, 2),
            "mileage_pay": round(mileage_pay, 2),
            "delivery_pay": round(delivery_pay, 2),
            "safety_bonus": round(safety_bonus, 2),
            "fuel_bonus": round(fuel_bonus, 2),
            "gross_pay": round(gross_pay, 2),
            "tax_amount": round(tax_amount, 2),
            "deductions": round(deductions, 2),
            "net_pay": round(net_pay, 2),
            "total_hours": round(total_hours, 2),
            "effective_hourly_rate": round(effective_hourly, 2),
        }

    def get_fleet_payroll_summary(self) -> dict:
        """Fleet-wide payroll summary."""
        items = self.list_unbound()
        total_gross = 0.0
        total_hours = 0.0
        driver_count = set()
        for item in items:
            rate = item.get("base_hourly_rate", 0)
            reg = item.get("regular_hours", 0)
            if isinstance(rate, (int, float)) and isinstance(reg, (int, float)):
                total_gross += rate * reg
                total_hours += reg
            driver_count.add(item.get("driver_id", ""))
        avg_rate = total_gross / total_hours if total_hours > 0 else 0.0
        return {
            "total_gross_base_pay": round(total_gross, 2),
            "total_hours": round(total_hours, 2),
            "avg_hourly_rate": round(avg_rate, 2),
            "unique_drivers": len(driver_count),
            "records": len(items),
        }

    def get_top_earners(self, limit: int = 10) -> list[dict]:
        items = self.list_unbound()
        earners: dict[str, float] = {}
        for item in items:
            did = item.get("driver_id", "unknown")
            rate = item.get("base_hourly_rate", 0)
            hrs = item.get("regular_hours", 0)
            if isinstance(rate, (int, float)) and isinstance(hrs, (int, float)):
                earners[did] = earners.get(did, 0) + rate * hrs
        ranked = [{"driver_id": k, "total_base_pay": round(v, 2)} for k, v in earners.items()]
        ranked.sort(key=lambda x: x["total_base_pay"], reverse=True)  # type: ignore[arg-type,return-value]
        return ranked[:limit]

    def apply_bonus(self, record_id: str, safety_bonus: float, fuel_bonus: float) -> dict:
        if safety_bonus < 0:
            raise ValidationError("Safety bonus cannot be negative")
        if fuel_bonus < 0:
            raise ValidationError("Fuel bonus cannot be negative")
        with self._guarded_write("apply_bonus", record_id) as items:
            item = next((i for i in items if i["id"] == record_id), None)
            if not item:
                raise NotFoundError(f"Record {record_id} not found")
            item["safety_bonus"] = safety_bonus
            item["fuel_bonus"] = fuel_bonus
            item["updated_at"] = current_timestamp()
        self._audit("apply_bonus", record_id, {"safety_bonus": safety_bonus, "fuel_bonus": fuel_bonus})
        return item
