"""Fleet insurance claims processing and tracking."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetInsuranceClaimsManager(BaseManager):
    """Fleet insurance claims processing and tracking."""

    COLLECTION_NAME = "insurance_claims"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"claim_number", "vehicle_id", "incident_date", "claim_type"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("claim_number", "")) > 50:
            raise ValidationError("claim_number too long (max 50)")
        if len(data.get("vehicle_id", "")) > 100:
            raise ValidationError("vehicle_id too long (max 100)")
        if len(data.get("description", "")) > 2000:
            raise ValidationError("description too long (max 2000)")
        if len(data.get("adjuster_name", "")) > 200:
            raise ValidationError("adjuster_name too long (max 200)")

    def _allowed_fields(self) -> set:
        return {
            "adjuster_name",
            "adjuster_phone",
            "claim_number",
            "claim_type",
            "claimant_name",
            "damage_amount",
            "deductible",
            "description",
            "fault_percentage",
            "incident_date",
            "notes",
            "payout_amount",
            "police_report_number",
            "policy_number",
            "repair_actual",
            "repair_estimate",
            "settlement_date",
            "subrogation_amount",
            "tags",
            "vehicle_id",
            "witness_count",
        }

    def calculate_loss_ratio(self, total_premiums: float) -> dict:
        """Compute calculate loss ratio."""

        if total_premiums <= 0:
            raise ValidationError("Total premiums must be positive")
        items = self.list_unbound()
        total_payouts = sum(float(i.get("payout_amount", 0)) for i in items)
        total_claims = len(items)
        avg_payout = round(total_payouts / total_claims, 2) if total_claims > 0 else 0.0
        loss_ratio = round(total_payouts / total_premiums * 100, 2)
        return {
            "total_premiums": total_premiums,
            "total_payouts": total_payouts,
            "loss_ratio_pct": loss_ratio,
            "total_claims": total_claims,
            "average_payout": avg_payout,
            "profitable": loss_ratio < 100,
            "risk_assessment": "high" if loss_ratio > 80 else "moderate" if loss_ratio > 60 else "low",
        }

    def claims_frequency_analysis(self) -> dict:
        """Compute claims frequency analysis."""

        items = self.list_unbound()
        by_type: dict[str, int] = {}
        by_month: dict[str, int] = {}
        by_vehicle: dict[str, int] = {}
        total_damage = 0.0
        for item in items:
            ctype = item.get("claim_type", "unknown")
            by_type[ctype] = by_type.get(ctype, 0) + 1
            date = item.get("incident_date", "")
            if len(date) >= 7:
                month = date[:7]
                by_month[month] = by_month.get(month, 0) + 1
            vid = item.get("vehicle_id", "")
            by_vehicle[vid] = by_vehicle.get(vid, 0) + 1
            total_damage += float(item.get("damage_amount", 0))
        repeat_vehicles = {k: v for k, v in by_vehicle.items() if v > 1}
        most_common_type = max(by_type, key=lambda k: by_type[k]) if by_type else ""
        return {
            "total_claims": len(items),
            "by_type": by_type,
            "by_month": dict(sorted(by_month.items())),
            "most_common_type": most_common_type,
            "repeat_claim_vehicles": len(repeat_vehicles),
            "total_damage": round(total_damage, 2),
            "avg_damage": round(total_damage / len(items), 2) if items else 0.0,
        }

    def subrogation_recovery_report(self) -> dict:
        """Compute subrogation recovery report."""

        items = self.list_unbound()
        total_damage = 0.0
        total_subrogation = 0.0
        recovered_claims = 0
        pending_claims = 0
        for item in items:
            damage = float(item.get("damage_amount", 0))
            subrogation = float(item.get("subrogation_amount", 0))
            total_damage += damage
            total_subrogation += subrogation
            fault = float(item.get("fault_percentage", 100))
            if fault < 50 and subrogation > 0:
                recovered_claims += 1
            elif fault < 50 and subrogation == 0:
                pending_claims += 1
        recovery_rate = round(total_subrogation / total_damage * 100, 2) if total_damage > 0 else 0.0
        return {
            "total_damage": round(total_damage, 2),
            "total_recovered": round(total_subrogation, 2),
            "recovery_rate_pct": recovery_rate,
            "recovered_claims": recovered_claims,
            "pending_recovery": pending_claims,
            "net_loss": round(total_damage - total_subrogation, 2),
        }

    def settle_claim(self, claim_id: str, payout_amount: float, settlement_date: str) -> dict:
        """Compute settle claim."""

        if payout_amount < 0:
            raise ValidationError("Payout amount cannot be negative")
        if not settlement_date:
            raise ValidationError("Settlement date is required")
        with self._guarded_write("settle_claim", claim_id) as items:
            item = next((i for i in items if i["id"] == claim_id), None)
            if not item:
                raise NotFoundError(f"Claim {claim_id} not found")
            item["payout_amount"] = payout_amount
            item["settlement_date"] = settlement_date
            item["updated_at"] = current_timestamp()
        self._audit(
            "settle_claim",
            claim_id,
            {
                "payout_amount": payout_amount,
                "settlement_date": settlement_date,
            },
        )
        return item

    def repair_variance_analysis(self) -> dict:
        """Compute repair variance analysis."""

        items = self.list_unbound()
        variances: list[dict] = []
        total_estimate = 0.0
        total_actual = 0.0
        over_budget_count = 0
        for item in items:
            estimate = float(item.get("repair_estimate", 0))
            actual = float(item.get("repair_actual", 0))
            if estimate > 0 and actual > 0:
                variance = actual - estimate
                variance_pct = round((variance / estimate) * 100, 2)
                total_estimate += estimate
                total_actual += actual
                if actual > estimate:
                    over_budget_count += 1
                variances.append(
                    {
                        "claim_id": item["id"],
                        "estimate": estimate,
                        "actual": actual,
                        "variance": round(variance, 2),
                        "variance_pct": variance_pct,
                    }
                )
        variances.sort(key=lambda x: abs(x["variance_pct"]), reverse=True)
        avg_variance_pct = (
            round((total_actual - total_estimate) / total_estimate * 100, 2) if total_estimate > 0 else 0.0
        )
        return {
            "claims_analyzed": len(variances),
            "total_estimated": round(total_estimate, 2),
            "total_actual": round(total_actual, 2),
            "avg_variance_pct": avg_variance_pct,
            "over_budget_count": over_budget_count,
            "over_budget_rate": round(over_budget_count / len(variances) * 100, 1) if variances else 0.0,
            "top_variances": variances[:10],
        }

    def fault_distribution(self) -> dict:
        """Compute fault distribution."""

        items = self.list_unbound()
        at_fault = 0
        not_at_fault = 0
        shared = 0
        unknown_fault = 0
        total_at_fault_damage = 0.0
        total_not_at_fault_damage = 0.0
        for item in items:
            fault = float(item.get("fault_percentage", -1))
            damage = float(item.get("damage_amount", 0))
            if fault < 0:
                unknown_fault += 1
            elif fault >= 80:
                at_fault += 1
                total_at_fault_damage += damage
            elif fault <= 20:
                not_at_fault += 1
                total_not_at_fault_damage += damage
            else:
                shared += 1
        total = len(items)
        return {
            "total_claims": total,
            "at_fault": at_fault,
            "not_at_fault": not_at_fault,
            "shared_fault": shared,
            "unknown_fault": unknown_fault,
            "at_fault_pct": round(at_fault / total * 100, 1) if total > 0 else 0.0,
            "at_fault_avg_damage": round(total_at_fault_damage / at_fault, 2) if at_fault > 0 else 0.0,
            "not_at_fault_avg_damage": round(total_not_at_fault_damage / not_at_fault, 2) if not_at_fault > 0 else 0.0,
        }
