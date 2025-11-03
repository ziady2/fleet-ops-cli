"""Fleet warranty management and claims tracking."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetWarrantyManagementManager(BaseManager):
    """Fleet warranty tracking and claims management."""

    COLLECTION_NAME = "fleet_warranty_management"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"vehicle_id", "warranty_type", "provider"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("vehicle_id", "")) > 100:
            raise ValidationError("vehicle_id too long (max 100)")
        if len(data.get("warranty_type", "")) > 100:
            raise ValidationError("warranty_type too long (max 100)")
        if len(data.get("provider", "")) > 200:
            raise ValidationError("provider too long (max 200)")

    def _allowed_fields(self) -> set:
        return {
            "claim_amount",
            "claim_count",
            "coverage_end_date",
            "coverage_start_date",
            "coverage_type",
            "deductible",
            "mileage_limit",
            "notes",
            "paid_amount",
            "pending_claims",
            "provider",
            "rejected_claims",
            "tags",
            "vehicle_id",
            "warranty_type",
        }

    def warranty_coverage_overview(self) -> dict:
        """Overview of warranty coverage across the fleet."""
        items = self.list_unbound()
        active_count = 0
        expired_count = 0
        total_coverage_value = 0.0
        by_type: dict[str, dict] = {}
        for item in items:
            end_date = item.get("coverage_end_date", "")
            now = current_timestamp()[:10]
            is_active = end_date >= now if end_date else False
            if is_active:
                active_count += 1
            else:
                expired_count += 1
            coverage = float(item.get("claim_amount", 0))
            total_coverage_value += coverage
            wtype = item.get("warranty_type", "standard")
            if wtype not in by_type:
                by_type[wtype] = {"active": 0, "expired": 0, "value": 0.0}
            if is_active:
                by_type[wtype]["active"] += 1
            else:
                by_type[wtype]["expired"] += 1
            by_type[wtype]["value"] += coverage
        result: list[dict] = []
        for wtype, data in by_type.items():
            result.append(
                {
                    "warranty_type": wtype,
                    "active": data["active"],
                    "expired": data["expired"],
                    "total_value": round(data["value"], 2),
                }
            )
        return {
            "total_warranties": len(items),
            "active": active_count,
            "expired": expired_count,
            "total_coverage_value": round(total_coverage_value, 2),
            "by_type": result,
        }

    def claims_analysis(self) -> dict:
        """Analyze warranty claims and payouts."""
        items = self.list_unbound()
        total_claims = 0
        total_paid = 0.0
        total_rejected = 0
        total_pending = 0
        by_provider: dict[str, dict] = {}
        for item in items:
            claims = int(item.get("claim_count", 0))
            paid = float(item.get("paid_amount", 0))
            rejected = int(item.get("rejected_claims", 0))
            pending = int(item.get("pending_claims", 0))
            provider = item.get("provider", "unknown")
            total_claims += claims
            total_paid += paid
            total_rejected += rejected
            total_pending += pending
            if provider not in by_provider:
                by_provider[provider] = {
                    "claims": 0,
                    "paid": 0.0,
                    "rejected": 0,
                }
            by_provider[provider]["claims"] += claims
            by_provider[provider]["paid"] += paid
            by_provider[provider]["rejected"] += rejected
        provider_summary: list[dict] = []
        for provider, data in by_provider.items():
            approval_rate = (
                round(
                    (data["claims"] - data["rejected"]) / data["claims"] * 100,
                    1,
                )
                if data["claims"] > 0
                else 0.0
            )
            provider_summary.append(
                {
                    "provider": provider,
                    "total_claims": data["claims"],
                    "total_paid": round(data["paid"], 2),
                    "approval_rate_pct": approval_rate,
                }
            )
        return {
            "total_claims": total_claims,
            "total_paid": round(total_paid, 2),
            "total_rejected": total_rejected,
            "total_pending": total_pending,
            "by_provider": provider_summary,
        }

    def expiring_warranties(self) -> dict:
        """Find warranties expiring soon."""
        items = self.list_unbound()
        now = current_timestamp()[:10]
        expiring: list[dict] = []
        for item in items:
            end_date = item.get("coverage_end_date", "")
            if end_date and end_date >= now:
                expiring.append(
                    {
                        "vehicle_id": item.get("vehicle_id", ""),
                        "warranty_type": item.get("warranty_type", ""),
                        "provider": item.get("provider", ""),
                        "coverage_end_date": end_date,
                    }
                )
        expiring.sort(key=lambda x: x["coverage_end_date"])
        return {"expiring_soon": expiring[:20]}

    def deductible_analysis(self) -> dict:
        """Analyze deductible costs across warranties."""
        items = self.list_unbound()
        deductibles: list[float] = []
        by_type: dict[str, list[float]] = {}
        for item in items:
            ded = float(item.get("deductible", 0))
            wtype = item.get("warranty_type", "standard")
            if ded > 0:
                deductibles.append(ded)
                if wtype not in by_type:
                    by_type[wtype] = []
                by_type[wtype].append(ded)
        avg_ded = round(sum(deductibles) / len(deductibles), 2) if deductibles else 0.0
        type_avg: dict[str, float] = {}
        for wtype, deds in by_type.items():
            type_avg[wtype] = round(sum(deds) / len(deds), 2)
        return {
            "avg_deductible": avg_ded,
            "min_deductible": round(min(deductibles), 2) if deductibles else 0.0,
            "max_deductible": round(max(deductibles), 2) if deductibles else 0.0,
            "by_warranty_type": type_avg,
        }

    def file_claim(self, warranty_id: str, amount: float) -> dict:
        """File a warranty claim."""
        if amount <= 0:
            raise ValidationError("Claim amount must be positive")
        with self._guarded_write("file_claim", warranty_id) as items:
            item = next((i for i in items if i["id"] == warranty_id), None)
            if not item:
                raise NotFoundError(f"Warranty {warranty_id} not found")
            current_claims = int(item.get("claim_count", 0))
            current_pending = int(item.get("pending_claims", 0))
            item["claim_count"] = current_claims + 1
            item["pending_claims"] = current_pending + 1
            item["claim_amount"] = round(float(item.get("claim_amount", 0)) + amount, 2)
            item["updated_at"] = current_timestamp()
        self._audit(
            "file_claim",
            warranty_id,
            {"amount": amount},
        )
        return item
