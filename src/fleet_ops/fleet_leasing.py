"""Fleet operations fleet leasing module."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .validators import sanitize_text


class FleetLeasingManager(BaseManager):
    """Manager for leases operations."""

    COLLECTION_NAME = "leases"

    def _validate_data(self, data: dict) -> None:
        """Validate required fields and string lengths."""
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"lease_end", "lease_start", "lessor", "monthly_payment", "vehicle_id"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("lessor", "")) > 200:
            raise ValidationError("lessor too long (max 200)")
        if len(data.get("vehicle_id", "")) > 100:
            raise ValidationError("vehicle_id too long (max 100)")
        if len(data.get("notes", "")) > 1000:
            raise ValidationError("notes too long (max 1000)")

    def _allowed_fields(self) -> set[str]:
        """Fields allowed in update operations."""
        return {
            "buyout_price",
            "early_termination_fee",
            "excess_mileage_rate",
            "insurance_included",
            "lease_end",
            "lease_start",
            "lessor",
            "maintenance_included",
            "mileage_limit",
            "monthly_payment",
            "notes",
            "residual_value",
            "tags",
            "vehicle_id",
        }

    def calculate_total_cost(self, lease_id: str) -> dict:
        """Calculate total cost of ownership over the lease term."""
        lease = self.get(lease_id)
        if not lease:
            raise NotFoundError(f"Lease {lease_id} not found")
        import datetime

        try:
            start = datetime.datetime.fromisoformat(lease["lease_start"].replace("Z", "+00:00"))
            end = datetime.datetime.fromisoformat(lease["lease_end"].replace("Z", "+00:00"))
            months = max(1, (end.year - start.year) * 12 + (end.month - start.month))
        except (ValueError, TypeError, KeyError):
            months = 12
        monthly = float(lease.get("monthly_payment", 0))
        total_payments = monthly * months
        down_payment = float(lease.get("down_payment", 0))
        fees = float(lease.get("acquisition_fee", 0)) + float(lease.get("disposition_fee", 0))
        excess_miles = max(0, float(lease.get("actual_mileage", 0)) - float(lease.get("mileage_limit", 0)))
        excess_cost = excess_miles * float(lease.get("excess_mileage_rate", 0.15))
        total = total_payments + down_payment + fees + excess_cost
        return {
            "lease_id": lease_id,
            "months": months,
            "total_payments": round(total_payments, 2),
            "down_payment": down_payment,
            "fees": round(fees, 2),
            "excess_mileage_cost": round(excess_cost, 2),
            "total_cost": round(total, 2),
            "effective_monthly": round(total / months, 2),
        }

    def evaluate_buyout(self, lease_id: str, market_value: float) -> dict:
        """Evaluate whether buying out a lease is financially sound."""
        if market_value < 0:
            raise ValidationError("market_value cannot be negative")
        lease = self.get(lease_id)
        if not lease:
            raise NotFoundError(f"Lease {lease_id} not found")
        residual = float(lease.get("residual_value", 0))
        buyout = float(lease.get("buyout_price", residual))
        equity = market_value - buyout
        recommendation = "buy" if equity > 0 else "return" if equity < -1000 else "neutral"
        import datetime

        try:
            end = datetime.datetime.fromisoformat(lease["lease_end"].replace("Z", "+00:00"))
            now = datetime.datetime.now(datetime.timezone.utc)
            months_remaining = max(0, (end.year - now.year) * 12 + (end.month - now.month))
        except (ValueError, TypeError, KeyError):
            months_remaining = 0
        remaining_payments = months_remaining * float(lease.get("monthly_payment", 0))
        return {
            "lease_id": lease_id,
            "market_value": market_value,
            "buyout_price": buyout,
            "equity": round(equity, 2),
            "remaining_payments": round(remaining_payments, 2),
            "months_remaining": months_remaining,
            "recommendation": recommendation,
        }

    def calculate_early_termination(self, lease_id: str) -> dict:
        """Calculate penalties for early lease termination."""
        lease = self.get(lease_id)
        if not lease:
            raise NotFoundError(f"Lease {lease_id} not found")
        import datetime

        try:
            end = datetime.datetime.fromisoformat(lease["lease_end"].replace("Z", "+00:00"))
            now = datetime.datetime.now(datetime.timezone.utc)
            months_remaining = max(0, (end.year - now.year) * 12 + (end.month - now.month))
        except (ValueError, TypeError, KeyError):
            months_remaining = 0
        monthly = float(lease.get("monthly_payment", 0))
        remaining_payments = monthly * months_remaining
        early_fee = float(lease.get("early_termination_fee", 0))
        disposition_fee = float(lease.get("disposition_fee", 0))
        total_penalty = early_fee + disposition_fee + (remaining_payments * 0.5)
        return {
            "lease_id": lease_id,
            "months_remaining": months_remaining,
            "remaining_payments": round(remaining_payments, 2),
            "early_termination_fee": early_fee,
            "disposition_fee": disposition_fee,
            "total_penalty": round(total_penalty, 2),
        }

    def get_expiring_leases(self, within_days: int = 90) -> list[dict]:
        """Get leases expiring within the given number of days."""
        import datetime

        items = self.list_unbound()
        now = datetime.datetime.now(datetime.timezone.utc)
        threshold = now + datetime.timedelta(days=within_days)
        expiring = []
        for lease in items:
            try:
                end_dt = datetime.datetime.fromisoformat(lease.get("lease_end", "").replace("Z", "+00:00"))
                if now <= end_dt <= threshold:
                    lease["days_until_expiry"] = (end_dt - now).days
                    expiring.append(lease)
            except (ValueError, TypeError):
                pass
        return sorted(expiring, key=lambda x: x.get("days_until_expiry", 999))

    def record_mileage_reading(self, lease_id: str, mileage: float) -> dict:
        """Record current mileage and calculate projected overage."""
        if mileage < 0:
            raise ValidationError("mileage cannot be negative")
        from .utils import current_timestamp

        with self._guarded_write("record_mileage", lease_id) as items:
            lease = next((le for le in items if le["id"] == lease_id), None)
            if not lease:
                raise NotFoundError(f"Lease {lease_id} not found")
            lease["actual_mileage"] = mileage
            lease["mileage_updated_at"] = current_timestamp()
            limit = float(lease.get("mileage_limit", 0))
            overage = max(0, mileage - limit)
            rate = float(lease.get("excess_mileage_rate", 0.15))
            lease["projected_overage_cost"] = round(overage * rate, 2)
            lease["updated_at"] = current_timestamp()
        self._audit("record_mileage", lease_id, {"mileage": mileage, "overage": overage})
        return lease
