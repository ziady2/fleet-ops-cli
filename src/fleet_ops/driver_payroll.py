"""Domain manager for driver payroll."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class DriverPayrollManager(BaseManager):
    """Manager for driver payroll operations."""

    COLLECTION_NAME = "driver_payroll"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"pay_period_start", "driver_id", "base_rate", "pay_period_end"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(str(data.get("driver_id", ""))) > 50:
            raise ValidationError("driver_id too long (max 50)")
        if len(str(data.get("notes", ""))) > 500:
            raise ValidationError("notes too long (max 500)")
        if len(str(data.get("currency", ""))) > 10:
            raise ValidationError("currency too long (max 10)")
        if len(str(data.get("payment_method", ""))) > 50:
            raise ValidationError("payment_method too long (max 50)")

    def _allowed_fields(self) -> set[str]:
        return {
            "base_rate",
            "deductions",
            "payment_method",
            "overtime_rate",
            "notes",
            "driver_id",
            "bonus",
            "pay_period_end",
            "currency",
            "pay_period_start",
        }

    def calculate_gross_pay(self, payroll_id: str, hours_regular: float, hours_overtime: float) -> dict:
        """Calculate gross pay with regular and overtime rates."""
        if hours_regular < 0 or hours_overtime < 0:
            raise ValidationError("Hours cannot be negative")
        if hours_regular > 168:
            raise ValidationError("Regular hours exceed biweekly maximum of 168")
        with self._guarded_write("calculate_pay", payroll_id) as items:
            record = next((r for r in items if r["id"] == payroll_id), None)
            if not record:
                raise NotFoundError(f"Payroll record {payroll_id} not found")
            base_rate = record.get("base_rate", 0.0)
            ot_rate = record.get("overtime_rate", base_rate * 1.5)
            regular_pay = hours_regular * base_rate
            overtime_pay = hours_overtime * ot_rate
            gross = regular_pay + overtime_pay + record.get("bonus", 0.0)
            record["hours_regular"] = hours_regular
            record["hours_overtime"] = hours_overtime
            record["regular_pay"] = round(regular_pay, 2)
            record["overtime_pay"] = round(overtime_pay, 2)
            record["gross_pay"] = round(gross, 2)
            record["updated_at"] = current_timestamp()
        self._audit("calculate_pay", payroll_id, {"gross": record["gross_pay"]})
        return record

    def apply_deductions(self, payroll_id: str, deductions: dict) -> dict:
        """Apply tax and benefit deductions. Deductions dict: {name: amount}."""
        for name, amount in deductions.items():
            if amount < 0:
                raise ValidationError(f"Deduction {name} cannot be negative")
            if len(name) > 100:
                raise ValidationError("Deduction name too long (max 100)")
        with self._guarded_write("apply_deductions", payroll_id) as items:
            record = next((r for r in items if r["id"] == payroll_id), None)
            if not record:
                raise NotFoundError(f"Payroll record {payroll_id} not found")
            gross = record.get("gross_pay", 0.0)
            total_deductions = sum(deductions.values())
            if total_deductions > gross:
                raise ValidationError("Total deductions exceed gross pay")
            record["deduction_items"] = deductions
            record["total_deductions"] = round(total_deductions, 2)
            record["net_pay"] = round(gross - total_deductions, 2)
            record["updated_at"] = current_timestamp()
        self._audit("apply_deductions", payroll_id, {"total": total_deductions})
        return record

    def get_driver_ytd_earnings(self, driver_id: str) -> dict:
        """Calculate year-to-date earnings for a driver."""
        if len(driver_id) > 50:
            raise ValidationError("driver_id too long (max 50)")
        records = self.list_unbound()
        driver_records = [r for r in records if r.get("driver_id") == driver_id]
        total_gross = sum(r.get("gross_pay", 0.0) for r in driver_records)
        total_deductions = sum(r.get("total_deductions", 0.0) for r in driver_records)
        total_net = sum(r.get("net_pay", 0.0) for r in driver_records)
        total_hours = sum(r.get("hours_regular", 0.0) + r.get("hours_overtime", 0.0) for r in driver_records)
        return {
            "driver_id": driver_id,
            "pay_periods": len(driver_records),
            "total_gross": round(total_gross, 2),
            "total_deductions": round(total_deductions, 2),
            "total_net": round(total_net, 2),
            "total_hours": round(total_hours, 2),
            "avg_per_period": round(total_gross / max(len(driver_records), 1), 2),
        }

    def approve_payroll(self, payroll_id: str, approver_id: str) -> dict:
        """Mark a payroll record as approved for payment."""
        if len(approver_id) > 50:
            raise ValidationError("approver_id too long (max 50)")
        with self._guarded_write("approve_payroll", payroll_id) as items:
            record = next((r for r in items if r["id"] == payroll_id), None)
            if not record:
                raise NotFoundError(f"Payroll record {payroll_id} not found")
            if not record.get("net_pay"):
                raise ValidationError("Cannot approve payroll without calculated net pay")
            if record.get("approved"):
                raise ValidationError("Payroll already approved")
            record["approved"] = True
            record["approved_by"] = approver_id
            record["approved_at"] = current_timestamp()
            record["updated_at"] = current_timestamp()
        self._audit("approve_payroll", payroll_id, {"approver": approver_id})
        return record

    def generate_payroll_summary(self, pay_period_start: str, pay_period_end: str) -> dict:
        """Generate a summary report for a pay period."""
        records = self.list_unbound()
        period_records = [
            r
            for r in records
            if r.get("pay_period_start") == pay_period_start and r.get("pay_period_end") == pay_period_end
        ]
        approved = [r for r in period_records if r.get("approved")]
        pending = [r for r in period_records if not r.get("approved")]
        total_gross = sum(r.get("gross_pay", 0.0) for r in period_records)
        total_net = sum(r.get("net_pay", 0.0) for r in period_records)
        return {
            "pay_period_start": pay_period_start,
            "pay_period_end": pay_period_end,
            "total_drivers": len(period_records),
            "approved_count": len(approved),
            "pending_count": len(pending),
            "total_gross": round(total_gross, 2),
            "total_net": round(total_net, 2),
            "avg_gross_per_driver": round(total_gross / max(len(period_records), 1), 2),
        }
