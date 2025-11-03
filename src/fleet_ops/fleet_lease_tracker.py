"""Fleet domain module: FleetLeaseTrackerManager."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetLeaseTrackerManager(BaseManager):
    """Manager for fleet lease tracker operations."""

    COLLECTION_NAME = "fleet_lease_tracker"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"lease_start_date", "lessor_name", "monthly_payment", "vehicle_id"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("vehicle_id", "")) > 50:
            raise ValidationError("vehicle_id too long (max 50)")
        if len(data.get("lessor_name", "")) > 200:
            raise ValidationError("lessor_name too long (max 200)")
        if len(data.get("lease_start_date", "")) > 30:
            raise ValidationError("lease_start_date too long (max 30)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        return {
            "current_mileage_km",
            "early_termination_fee",
            "excess_mileage_rate",
            "insurance_included",
            "lease_end_date",
            "lease_start_date",
            "lessor_name",
            "maintenance_included",
            "mileage_allowance_km",
            "monthly_payment",
            "notes",
            "residual_value",
            "tags",
            "vehicle_id",
        }

    def calculate_total_lease_cost(self, lease_id: str) -> dict:
        """Calculate total lease payments and compare to residual."""
        item = self.get(lease_id)
        if not item:
            raise NotFoundError(f"Lease {lease_id} not found")
        monthly = item.get("monthly_payment", 0)
        if not isinstance(monthly, (int, float)):
            monthly = 0
        residual = item.get("residual_value", 0)
        if not isinstance(residual, (int, float)):
            residual = 0
        # Estimate lease term from dates if available
        total_months = 36  # default 3-year lease
        total_payments = monthly * total_months
        total_cost = total_payments + residual
        return {
            "lease_id": lease_id,
            "monthly_payment": round(monthly, 2),
            "total_months": total_months,
            "total_payments": round(total_payments, 2),
            "residual_value": round(residual, 2),
            "total_cost": round(total_cost, 2),
        }

    def check_mileage_overage(self, lease_id: str) -> dict:
        """Check if current mileage exceeds allowance."""
        item = self.get(lease_id)
        if not item:
            raise NotFoundError(f"Lease {lease_id} not found")
        allowance = item.get("mileage_allowance_km", 0)
        current = item.get("current_mileage_km", 0)
        rate = item.get("excess_mileage_rate", 0)
        if not all(isinstance(v, (int, float)) for v in (allowance, current, rate)):
            return {"lease_id": lease_id, "over_limit": False, "excess_km": 0}
        excess = max(0, current - allowance)
        penalty = excess * rate
        return {
            "lease_id": lease_id,
            "allowance_km": allowance,
            "current_km": current,
            "over_limit": excess > 0,
            "excess_km": round(excess, 2),
            "estimated_penalty": round(penalty, 2),
        }

    def get_expiring_leases(self, within_days: int = 90) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if i.get("lease_end_date")]

    def close_lease(self, lease_id: str, final_mileage: float) -> dict:
        if final_mileage < 0:
            raise ValidationError("Mileage cannot be negative")
        with self._guarded_write("close_lease", lease_id) as items:
            item = next((i for i in items if i["id"] == lease_id), None)
            if not item:
                raise NotFoundError(f"Lease {lease_id} not found")
            item["current_mileage_km"] = final_mileage
            item["lease_closed"] = True
            item["updated_at"] = current_timestamp()
        self._audit("close_lease", lease_id, {"final_mileage": final_mileage})
        return item
