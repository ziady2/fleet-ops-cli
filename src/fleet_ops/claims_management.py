"""Fleet operations claims management module."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .validators import sanitize_text


class ClaimsManager(BaseManager):
    """Manager for claims operations."""

    COLLECTION_NAME = "claims"

    def _validate_data(self, data: dict) -> None:
        """Validate required fields and string lengths."""
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"claim_number", "claim_type", "claimant_id", "incident_id"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("claim_number", "")) > 50:
            raise ValidationError("claim_number too long (max 50)")
        if len(data.get("policy_number", "")) > 100:
            raise ValidationError("policy_number too long (max 100)")
        if len(data.get("description", "")) > 2000:
            raise ValidationError("description too long (max 2000)")

    def _allowed_fields(self) -> set[str]:
        """Fields allowed in update operations."""
        return {
            "adjuster_id",
            "claim_amount",
            "claim_number",
            "claim_type",
            "claimant_id",
            "deductible",
            "description",
            "incident_id",
            "notes",
            "policy_number",
            "reserve_amount",
            "tags",
        }

    def set_reserve(self, claim_id: str, amount: float, reason: str = "") -> dict:
        """Set or update the financial reserve for a claim."""
        if amount < 0:
            raise ValidationError("Reserve amount cannot be negative")
        if len(reason) > 500:
            raise ValidationError("reason too long (max 500)")
        from .utils import current_timestamp

        with self._guarded_write("set_reserve", claim_id) as items:
            claim = next((c for c in items if c["id"] == claim_id), None)
            if not claim:
                raise NotFoundError(f"Claim {claim_id} not found")
            old_reserve = float(claim.get("reserve_amount", 0))
            claim["reserve_amount"] = amount
            reserve_history = claim.get("reserve_history", [])
            reserve_history.append(
                {
                    "old_amount": old_reserve,
                    "new_amount": amount,
                    "reason": reason,
                    "changed_at": current_timestamp(),
                }
            )
            claim["reserve_history"] = reserve_history[-20:]
            claim["updated_at"] = current_timestamp()
        self._audit(
            "set_reserve",
            claim_id,
            {
                "old": old_reserve,
                "new": amount,
                "reason": reason,
            },
        )
        return claim

    def assess_liability(self, claim_id: str, our_fault_pct: float) -> dict:
        """Assess liability split and calculate our exposure."""
        if not 0 <= our_fault_pct <= 100:
            raise ValidationError("our_fault_pct must be 0-100")
        claim = self.get(claim_id)
        if not claim:
            raise NotFoundError(f"Claim {claim_id} not found")
        claim_amount = float(claim.get("claim_amount", 0))
        deductible = float(claim.get("deductible", 0))
        our_share = claim_amount * (our_fault_pct / 100)
        after_deductible = max(0, our_share - deductible)
        subrogation_potential = claim_amount * ((100 - our_fault_pct) / 100)
        return {
            "claim_id": claim_id,
            "claim_amount": claim_amount,
            "our_fault_pct": our_fault_pct,
            "our_share": round(our_share, 2),
            "deductible": deductible,
            "net_exposure": round(after_deductible, 2),
            "subrogation_potential": round(subrogation_potential, 2),
        }

    def settle_claim(self, claim_id: str, settlement_amount: float, settlement_type: str = "full") -> dict:
        """Settle a claim with final payment amount."""
        if settlement_amount < 0:
            raise ValidationError("settlement_amount cannot be negative")
        valid_types = ("full", "partial", "denied", "withdrawn")
        if settlement_type not in valid_types:
            raise ValidationError(f"Invalid settlement_type: {settlement_type}. Valid: {valid_types}")
        from .utils import current_timestamp

        with self._guarded_write("settle_claim", claim_id) as items:
            claim = next((c for c in items if c["id"] == claim_id), None)
            if not claim:
                raise NotFoundError(f"Claim {claim_id} not found")
            if claim.get("claim_status") == "settled":
                raise ValidationError("Claim already settled")
            claim["settlement_amount"] = settlement_amount
            claim["settlement_type"] = settlement_type
            claim["claim_status"] = "settled"
            claim["settled_at"] = current_timestamp()
            original = float(claim.get("claim_amount", 0))
            claim["savings"] = round(max(0, original - settlement_amount), 2)
            claim["updated_at"] = current_timestamp()
        self._audit(
            "settle_claim",
            claim_id,
            {
                "amount": settlement_amount,
                "type": settlement_type,
            },
        )
        return claim

    def get_loss_ratio(self, year: int) -> dict:
        """Calculate loss ratio (claims paid vs premiums) for a year."""
        items = self.list_unbound()
        total_paid = 0.0
        total_reserved = 0.0
        claim_count = 0
        settled_count = 0
        for claim in items:
            created = claim.get("created_at", "")
            if not created.startswith(str(year)):
                continue
            claim_count += 1
            total_reserved += float(claim.get("reserve_amount", 0))
            if claim.get("claim_status") == "settled":
                total_paid += float(claim.get("settlement_amount", 0))
                settled_count += 1
        avg_settlement = total_paid / settled_count if settled_count else 0
        return {
            "year": year,
            "total_claims": claim_count,
            "settled_claims": settled_count,
            "total_paid": round(total_paid, 2),
            "total_reserved": round(total_reserved, 2),
            "avg_settlement": round(avg_settlement, 2),
        }

    def track_subrogation(self, claim_id: str, amount_recovered: float, from_party: str) -> dict:
        """Record recovery of costs from a third party."""
        if amount_recovered < 0:
            raise ValidationError("amount_recovered cannot be negative")
        if len(from_party) > 200:
            raise ValidationError("from_party too long (max 200)")
        from .utils import current_timestamp

        with self._guarded_write("track_subrogation", claim_id) as items:
            claim = next((c for c in items if c["id"] == claim_id), None)
            if not claim:
                raise NotFoundError(f"Claim {claim_id} not found")
            recoveries = claim.get("subrogation_recoveries", [])
            recoveries.append(
                {
                    "amount": amount_recovered,
                    "from_party": from_party,
                    "recovered_at": current_timestamp(),
                }
            )
            claim["subrogation_recoveries"] = recoveries
            total_recovered = sum(r["amount"] for r in recoveries)
            claim["total_recovered"] = round(total_recovered, 2)
            claim["updated_at"] = current_timestamp()
        self._audit(
            "track_subrogation",
            claim_id,
            {
                "amount": amount_recovered,
                "from_party": from_party,
            },
        )
        return claim
