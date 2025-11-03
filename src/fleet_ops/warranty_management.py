"""Domain manager for warranties."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp, generate_id
from .validators import sanitize_text


class WarrantyManagementManager(BaseManager):
    """Manager for warranties operations."""

    COLLECTION_NAME = "warranties"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"provider", "start_date", "vehicle_id", "warranty_type", "end_date"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(str(data.get("vehicle_id", ""))) > 50:
            raise ValidationError("vehicle_id too long (max 50)")
        if len(str(data.get("warranty_type", ""))) > 50:
            raise ValidationError("warranty_type too long (max 50)")
        if len(str(data.get("provider", ""))) > 100:
            raise ValidationError("provider too long (max 100)")
        if len(str(data.get("notes", ""))) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        return {
            "provider",
            "start_date",
            "deductible",
            "warranty_type",
            "mileage_limit",
            "vehicle_id",
            "notes",
            "end_date",
            "coverage_limit",
        }

    def check_warranty_coverage(
        self, warranty_id: str, repair_type: str, repair_cost: float, current_mileage: float = 0
    ) -> dict:
        """Check if a repair is covered under warranty."""
        if len(repair_type) > 100:
            raise ValidationError("repair_type too long (max 100)")
        if repair_cost < 0:
            raise ValidationError("repair_cost cannot be negative")
        warranties = self.list_unbound()
        warranty = next((w for w in warranties if w["id"] == warranty_id), None)
        if not warranty:
            raise NotFoundError(f"Warranty {warranty_id} not found")
        from datetime import datetime

        now = datetime.utcnow().isoformat()
        end = warranty.get("end_date", "")
        expired = end < now if end else True
        mileage_limit = warranty.get("mileage_limit", 0)
        mileage_exceeded = current_mileage > mileage_limit if mileage_limit > 0 else False
        coverage_limit = warranty.get("coverage_limit", 0)
        claims = warranty.get("claims", [])
        total_claimed = sum(c.get("approved_amount", 0) for c in claims)
        remaining_coverage = max(0, coverage_limit - total_claimed) if coverage_limit > 0 else float("inf")
        deductible = warranty.get("deductible", 0)
        covered = not expired and not mileage_exceeded and repair_cost <= remaining_coverage
        out_of_pocket = deductible if covered else repair_cost
        return {
            "warranty_id": warranty_id,
            "repair_type": repair_type,
            "repair_cost": round(repair_cost, 2),
            "covered": covered,
            "expired": expired,
            "mileage_exceeded": mileage_exceeded,
            "remaining_coverage": round(remaining_coverage, 2) if remaining_coverage != float("inf") else "unlimited",
            "deductible": round(deductible, 2),
            "estimated_out_of_pocket": round(out_of_pocket, 2),
        }

    def file_claim(self, warranty_id: str, repair_type: str, repair_cost: float, description: str) -> dict:
        """File a warranty claim."""
        if len(repair_type) > 100:
            raise ValidationError("repair_type too long (max 100)")
        if len(description) > 500:
            raise ValidationError("description too long (max 500)")
        if repair_cost <= 0:
            raise ValidationError("repair_cost must be positive")
        with self._guarded_write("file_claim", warranty_id) as items:
            warranty = next((w for w in items if w["id"] == warranty_id), None)
            if not warranty:
                raise NotFoundError(f"Warranty {warranty_id} not found")
            claims = warranty.get("claims", [])
            deductible = warranty.get("deductible", 0)
            approved_amount = max(0, repair_cost - deductible)
            claim = {
                "id": generate_id(),
                "repair_type": repair_type,
                "repair_cost": round(repair_cost, 2),
                "deductible": round(deductible, 2),
                "approved_amount": round(approved_amount, 2),
                "description": description,
                "filed_at": current_timestamp(),
                "status": "pending",
            }
            claims.append(claim)
            warranty["claims"] = claims
            warranty["total_claims"] = len(claims)
            warranty["total_claimed_amount"] = round(sum(c["approved_amount"] for c in claims), 2)
            warranty["updated_at"] = current_timestamp()
        self._audit("file_claim", warranty_id, {"claim_id": claim["id"], "amount": approved_amount})
        return warranty

    def get_expiring_warranties(self, days_ahead: int = 90) -> list[dict]:
        """Get warranties expiring within the next N days."""
        if days_ahead < 0:
            raise ValidationError("days_ahead cannot be negative")
        from datetime import datetime, timedelta

        now = datetime.utcnow()
        cutoff = (now + timedelta(days=days_ahead)).isoformat()
        now_str = now.isoformat()
        warranties = self.list_unbound()
        return [w for w in warranties if w.get("end_date", "") >= now_str and w.get("end_date", "") <= cutoff]

    def get_warranty_cost_savings(self) -> dict:
        """Calculate total cost savings from warranty claims."""
        warranties = self.list_unbound()
        total_repair_cost = 0.0
        total_approved = 0.0
        total_deductibles = 0.0
        claim_count = 0
        for w in warranties:
            for c in w.get("claims", []):
                total_repair_cost += c.get("repair_cost", 0)
                total_approved += c.get("approved_amount", 0)
                total_deductibles += c.get("deductible", 0)
                claim_count += 1
        return {
            "total_warranties": len(warranties),
            "total_claims": claim_count,
            "total_repair_cost": round(total_repair_cost, 2),
            "total_covered": round(total_approved, 2),
            "total_deductibles_paid": round(total_deductibles, 2),
            "net_savings": round(total_approved - total_deductibles, 2),
            "avg_claim_amount": round(total_approved / max(claim_count, 1), 2),
        }
