"""Fleet operations expense management module."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .validators import sanitize_text


class ExpenseManager(BaseManager):
    """Manager for expenses operations."""

    COLLECTION_NAME = "expenses"

    def _validate_data(self, data: dict) -> None:
        """Validate required fields and string lengths."""
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"amount", "driver_id", "expense_date", "expense_type"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("receipt_number", "")) > 100:
            raise ValidationError("receipt_number too long (max 100)")
        if len(data.get("vendor", "")) > 200:
            raise ValidationError("vendor too long (max 200)")
        if len(data.get("description", "")) > 500:
            raise ValidationError("description too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        """Fields allowed in update operations."""
        return {
            "amount",
            "approved",
            "description",
            "driver_id",
            "expense_date",
            "expense_type",
            "notes",
            "receipt_number",
            "reimbursable",
            "tags",
            "trip_id",
            "vehicle_id",
            "vendor",
        }

    def calculate_per_diem(self, driver_id: str, start_date: str, end_date: str, daily_rate: float = 55.0) -> dict:
        """Calculate per diem allowance for a trip period."""
        if len(driver_id) > 100:
            raise ValidationError("driver_id too long (max 100)")
        if daily_rate < 0:
            raise ValidationError("daily_rate cannot be negative")
        import datetime

        try:
            start = datetime.datetime.fromisoformat(start_date.replace("Z", "+00:00"))
            end = datetime.datetime.fromisoformat(end_date.replace("Z", "+00:00"))
        except (ValueError, TypeError) as exc:
            raise ValidationError(f"Invalid date: {exc}") from exc
        total_days = max(0, (end - start).days)
        partial_first = 0.75
        partial_last = 0.75
        if total_days <= 1:
            allowance = daily_rate * total_days
        else:
            full_days = max(0, total_days - 2)
            allowance = (partial_first + full_days + partial_last) * daily_rate
        items = self.list_unbound()
        already_claimed = sum(
            float(e.get("amount", 0))
            for e in items
            if e.get("driver_id") == driver_id
            and e.get("expense_type") == "per_diem"
            and start_date <= e.get("expense_date", "") <= end_date
        )
        return {
            "driver_id": driver_id,
            "period": {"start": start_date, "end": end_date},
            "total_days": total_days,
            "daily_rate": daily_rate,
            "calculated_allowance": round(allowance, 2),
            "already_claimed": round(already_claimed, 2),
            "remaining": round(max(0, allowance - already_claimed), 2),
        }

    def check_policy_compliance(self, expense_id: str) -> dict:
        """Check if an expense meets company reimbursement policy."""
        expense = self.get(expense_id)
        if not expense:
            raise NotFoundError(f"Expense {expense_id} not found")
        violations: list[str] = []
        amount = float(expense.get("amount", 0))
        etype = expense.get("expense_type", "")
        limits: dict[str, float] = {
            "meal": 75.0,
            "lodging": 200.0,
            "fuel": 500.0,
            "parking": 50.0,
            "toll": 100.0,
            "supplies": 150.0,
        }
        limit = limits.get(etype, 300.0)
        if amount > limit:
            violations.append(f"Amount {amount} exceeds {etype} limit of {limit}")
        if not expense.get("receipt_number") and amount > 25:
            violations.append("Receipt required for expenses over $25")
        if not expense.get("description"):
            violations.append("Description is required")
        return {
            "expense_id": expense_id,
            "compliant": len(violations) == 0,
            "violations": violations,
            "auto_approved": len(violations) == 0 and amount <= 25,
        }

    def approve_expense(self, expense_id: str, approver_id: str) -> dict:
        """Approve an expense for reimbursement."""
        if len(approver_id) > 100:
            raise ValidationError("approver_id too long (max 100)")
        from .utils import current_timestamp

        with self._guarded_write("approve_expense", expense_id) as items:
            expense = next((e for e in items if e["id"] == expense_id), None)
            if not expense:
                raise NotFoundError(f"Expense {expense_id} not found")
            if expense.get("approved"):
                raise ValidationError("Expense already approved")
            expense["approved"] = True
            expense["approved_by"] = approver_id
            expense["approved_at"] = current_timestamp()
            expense["updated_at"] = current_timestamp()
        self._audit("approve_expense", expense_id, {"approver": approver_id})
        return expense

    def get_expense_report(self, driver_id: str, month: str) -> dict:
        """Generate a monthly expense report for a driver."""
        if len(driver_id) > 100:
            raise ValidationError("driver_id too long (max 100)")
        items = self.list_unbound()
        monthly = [e for e in items if e.get("driver_id") == driver_id and e.get("expense_date", "").startswith(month)]
        by_type: dict[str, float] = {}
        total = 0.0
        reimbursable_total = 0.0
        pending_approval = 0
        for exp in monthly:
            amt = float(exp.get("amount", 0))
            etype = exp.get("expense_type", "other")
            by_type[etype] = by_type.get(etype, 0) + amt
            total += amt
            if exp.get("reimbursable"):
                reimbursable_total += amt
            if not exp.get("approved"):
                pending_approval += 1
        return {
            "driver_id": driver_id,
            "month": month,
            "total_expenses": round(total, 2),
            "reimbursable": round(reimbursable_total, 2),
            "pending_approval": pending_approval,
            "expense_count": len(monthly),
            "by_type": {k: round(v, 2) for k, v in by_type.items()},
        }

    def detect_duplicate_claims(self, days_window: int = 7) -> list[dict]:
        """Find potential duplicate expense claims."""
        import datetime

        items = self.list_unbound()
        duplicates: list[dict] = []
        seen: dict[str, list[dict]] = {}
        for exp in items:
            key = f"{exp.get('driver_id')}_{exp.get('amount')}_{exp.get('vendor')}"
            if key not in seen:
                seen[key] = []
            seen[key].append(exp)
        for key, group in seen.items():
            if len(group) < 2:
                continue
            group.sort(key=lambda x: x.get("expense_date", ""))
            for i in range(1, len(group)):
                try:
                    d1 = datetime.datetime.fromisoformat(group[i - 1].get("expense_date", "").replace("Z", "+00:00"))
                    d2 = datetime.datetime.fromisoformat(group[i].get("expense_date", "").replace("Z", "+00:00"))
                    if abs((d2 - d1).days) <= days_window:
                        duplicates.append(
                            {
                                "expense_ids": [group[i - 1]["id"], group[i]["id"]],
                                "driver_id": group[i].get("driver_id"),
                                "amount": float(group[i].get("amount", 0)),
                                "vendor": group[i].get("vendor"),
                                "days_apart": abs((d2 - d1).days),
                            }
                        )
                except (ValueError, TypeError):
                    pass
        return duplicates
