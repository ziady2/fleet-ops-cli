"""Fleet operations customer management module."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .validators import sanitize_text


class CustomerManager(BaseManager):
    """Manager for customers operations."""

    COLLECTION_NAME = "customers"

    def _validate_data(self, data: dict) -> None:
        """Validate required fields and string lengths."""
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"account_type", "company_name", "contact_email", "contact_phone"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("company_name", "")) > 200:
            raise ValidationError("company_name too long (max 200)")
        if len(data.get("contact_email", "")) > 254:
            raise ValidationError("contact_email too long (max 254)")
        if len(data.get("address", "")) > 500:
            raise ValidationError("address too long (max 500)")
        if len(data.get("tax_id", "")) > 50:
            raise ValidationError("tax_id too long (max 50)")

    def _allowed_fields(self) -> set[str]:
        """Fields allowed in update operations."""
        return {
            "account_type",
            "address",
            "billing_address",
            "company_name",
            "contact_email",
            "contact_phone",
            "credit_limit",
            "industry",
            "notes",
            "payment_terms_days",
            "region",
            "sla_tier",
            "tags",
            "tax_id",
        }

    def calculate_credit_score(self, customer_id: str) -> dict:
        """Calculate a credit score based on payment history and account age."""
        customer = self.get(customer_id)
        if not customer:
            raise NotFoundError(f"Customer {customer_id} not found")
        import datetime

        created = customer.get("created_at", "")
        try:
            created_dt = datetime.datetime.fromisoformat(created.replace("Z", "+00:00"))
            now_dt = datetime.datetime.now(datetime.timezone.utc)
            age_days = (now_dt - created_dt).days
        except (ValueError, TypeError):
            age_days = 0
        base_score = 500
        age_bonus = min(age_days // 30, 100)
        credit_limit = customer.get("credit_limit", 0)
        limit_bonus = min(int(credit_limit) // 1000, 50) if credit_limit else 0
        payment_terms = customer.get("payment_terms_days", 30)
        terms_penalty = max(0, (payment_terms - 30) // 10) * 5
        late_payments = customer.get("late_payment_count", 0)
        late_penalty = late_payments * 20
        score = max(300, min(850, base_score + age_bonus + limit_bonus - terms_penalty - late_penalty))
        rating = "excellent" if score >= 750 else "good" if score >= 650 else "fair" if score >= 550 else "poor"
        return {
            "customer_id": customer_id,
            "score": score,
            "rating": rating,
            "factors": {
                "account_age_days": age_days,
                "age_bonus": age_bonus,
                "limit_bonus": limit_bonus,
                "terms_penalty": terms_penalty,
                "late_penalty": late_penalty,
            },
        }

    def check_credit_available(self, customer_id: str, amount: float) -> dict:
        """Check if a customer has enough credit for a transaction."""
        customer = self.get(customer_id)
        if not customer:
            raise NotFoundError(f"Customer {customer_id} not found")
        credit_limit = float(customer.get("credit_limit", 0))
        outstanding = float(customer.get("outstanding_balance", 0))
        available = credit_limit - outstanding
        approved = amount <= available
        return {
            "customer_id": customer_id,
            "requested": amount,
            "credit_limit": credit_limit,
            "outstanding": outstanding,
            "available": available,
            "approved": approved,
            "shortfall": max(0, amount - available) if not approved else 0,
        }

    def record_late_payment(self, customer_id: str, invoice_id: str, days_late: int) -> dict:
        """Record a late payment and update the customer penalty history."""
        if days_late < 0:
            raise ValidationError("days_late cannot be negative")
        if len(invoice_id) > 100:
            raise ValidationError("invoice_id too long (max 100)")
        from .utils import current_timestamp

        with self._guarded_write("record_late_payment", customer_id) as items:
            customer = next((c for c in items if c["id"] == customer_id), None)
            if not customer:
                raise NotFoundError(f"Customer {customer_id} not found")
            count = customer.get("late_payment_count", 0) + 1
            customer["late_payment_count"] = count
            history = customer.get("late_payment_history", [])
            history.append(
                {
                    "invoice_id": invoice_id,
                    "days_late": days_late,
                    "recorded_at": current_timestamp(),
                }
            )
            customer["late_payment_history"] = history[-50:]
            if days_late > 60:
                customer["account_status"] = "suspended"
            elif days_late > 30:
                customer["account_status"] = "warning"
            penalty_rate = 0.015 if days_late <= 30 else 0.025 if days_late <= 60 else 0.05
            customer["current_penalty_rate"] = penalty_rate
            customer["updated_at"] = current_timestamp()
        self._audit(
            "record_late_payment",
            customer_id,
            {
                "invoice_id": invoice_id,
                "days_late": days_late,
                "penalty_rate": penalty_rate,
            },
        )
        return customer

    def upgrade_sla_tier(self, customer_id: str, new_tier: str) -> dict:
        """Upgrade or downgrade a customer SLA tier with validation."""
        valid_tiers = ("bronze", "silver", "gold", "platinum", "enterprise")
        if new_tier not in valid_tiers:
            raise ValidationError(f"Invalid SLA tier: {new_tier}. Valid: {valid_tiers}")
        from .utils import current_timestamp

        with self._guarded_write("upgrade_sla_tier", customer_id) as items:
            customer = next((c for c in items if c["id"] == customer_id), None)
            if not customer:
                raise NotFoundError(f"Customer {customer_id} not found")
            old_tier = customer.get("sla_tier", "bronze")
            old_idx = valid_tiers.index(old_tier) if old_tier in valid_tiers else 0
            new_idx = valid_tiers.index(new_tier)
            customer["sla_tier"] = new_tier
            customer["sla_changed_at"] = current_timestamp()
            direction = "upgrade" if new_idx > old_idx else "downgrade" if new_idx < old_idx else "unchanged"
            customer["updated_at"] = current_timestamp()
        self._audit(
            "upgrade_sla_tier",
            customer_id,
            {
                "old_tier": old_tier,
                "new_tier": new_tier,
                "direction": direction,
            },
        )
        return customer

    def get_overdue_accounts(self, threshold_days: int = 30) -> list[dict]:
        """Get customers with outstanding balances past threshold."""
        import datetime

        items = self.list_unbound()
        overdue = []
        now = datetime.datetime.now(datetime.timezone.utc)
        for c in items:
            if float(c.get("outstanding_balance", 0)) <= 0:
                continue
            last_payment = c.get("last_payment_date", "")
            if not last_payment:
                overdue.append(c)
                continue
            try:
                last_dt = datetime.datetime.fromisoformat(last_payment.replace("Z", "+00:00"))
                days_since = (now - last_dt).days
                if days_since > threshold_days:
                    overdue.append(c)
            except (ValueError, TypeError):
                overdue.append(c)
        return overdue

    def calculate_lifetime_value(self, customer_id: str) -> dict:
        """Calculate the customer lifetime value from transaction history."""
        customer = self.get(customer_id)
        if not customer:
            raise NotFoundError(f"Customer {customer_id} not found")
        import datetime

        created = customer.get("created_at", "")
        try:
            created_dt = datetime.datetime.fromisoformat(created.replace("Z", "+00:00"))
            now_dt = datetime.datetime.now(datetime.timezone.utc)
            months_active = max(1, (now_dt - created_dt).days // 30)
        except (ValueError, TypeError):
            months_active = 1
        total_revenue = float(customer.get("total_revenue", 0))
        total_costs = float(customer.get("total_service_costs", 0))
        monthly_revenue = total_revenue / months_active
        monthly_profit = (total_revenue - total_costs) / months_active
        avg_contract_months = 24
        projected_ltv = monthly_profit * avg_contract_months
        return {
            "customer_id": customer_id,
            "months_active": months_active,
            "total_revenue": total_revenue,
            "total_costs": total_costs,
            "monthly_revenue": round(monthly_revenue, 2),
            "monthly_profit": round(monthly_profit, 2),
            "projected_ltv": round(projected_ltv, 2),
        }
