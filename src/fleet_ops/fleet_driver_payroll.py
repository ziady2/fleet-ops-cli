"""Fleet domain module: FleetDriverPayrollManager."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetDriverPayrollManager(BaseManager):
    """Manager for fleet driver payroll operations."""

    COLLECTION_NAME = "fleet_driver_payroll"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"base_salary", "currency", "driver_id", "pay_period"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("driver_id", "")) > 50:
            raise ValidationError("driver_id too long (max 50)")
        if len(data.get("pay_period", "")) > 30:
            raise ValidationError("pay_period too long (max 30)")
        if len(data.get("currency", "")) > 10:
            raise ValidationError("currency too long (max 10)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        return {
            "base_salary",
            "bonus_amount",
            "currency",
            "deductions",
            "driver_id",
            "mileage_allowance",
            "net_pay",
            "notes",
            "overtime_hours",
            "overtime_rate",
            "pay_period",
            "per_diem",
            "tags",
            "tax_withholding",
        }

    def finalize_payroll(self, payroll_id: str, net_pay: float) -> dict:
        if net_pay < 0:
            raise ValidationError("Net pay cannot be negative")
        with self._guarded_write("finalize_payroll", payroll_id) as items:
            item = next((i for i in items if i["id"] == payroll_id), None)
            if not item:
                raise NotFoundError(f"FleetDriverPayrollManager item {payroll_id} not found")
            item["net_pay"] = net_pay
            item["finalized_at"] = current_timestamp()
            item["updated_at"] = current_timestamp()
        self._audit("finalize_payroll", payroll_id, {"net_pay": net_pay})
        return item

    def get_payroll_by_driver(self, driver_id: str) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if i.get("driver_id") == driver_id]

    def calculate_total_payroll(self) -> float:
        items = self.list_unbound()
        return sum(i.get("net_pay", 0) for i in items if isinstance(i.get("net_pay"), (int, float)))

    def get_unfinalized_payrolls(self) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if not i.get("finalized_at")]

    def calculate_avg_overtime(self) -> float:
        items = self.list_unbound()
        hours = [i["overtime_hours"] for i in items if isinstance(i.get("overtime_hours"), (int, float))]
        if not hours:
            return 0.0
        return sum(hours) / len(hours)
