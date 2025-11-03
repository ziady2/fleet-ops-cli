"""Fleet contract negotiation tracking."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetContractNegotiationManager(BaseManager):
    """Fleet contract negotiation and vendor management."""

    COLLECTION_NAME = "fleet_contract_negotiation"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"contract_name", "vendor", "contract_type"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("contract_name", "")) > 300:
            raise ValidationError("contract_name too long (max 300)")
        if len(data.get("vendor", "")) > 200:
            raise ValidationError("vendor too long (max 200)")
        if len(data.get("contract_type", "")) > 100:
            raise ValidationError("contract_type too long (max 100)")

    def _allowed_fields(self) -> set:
        return {
            "annual_value",
            "auto_renewal",
            "contract_name",
            "contract_type",
            "counter_offers",
            "discount_pct",
            "effective_date",
            "expiry_date",
            "negotiation_stage",
            "negotiation_rounds",
            "notes",
            "original_value",
            "savings_achieved",
            "tags",
            "terms_summary",
            "vendor",
        }

    def negotiation_pipeline(self) -> dict:
        """Overview of contract negotiations in pipeline."""
        items = self.list_unbound()
        by_stage: dict[str, dict] = {}
        total_value = 0.0
        for item in items:
            stage = item.get("negotiation_stage", "initial")
            value = float(item.get("annual_value", 0))
            total_value += value
            if stage not in by_stage:
                by_stage[stage] = {"count": 0, "value": 0.0}
            by_stage[stage]["count"] += 1
            by_stage[stage]["value"] += value
        result: list[dict] = []
        for stage, data in by_stage.items():
            result.append(
                {
                    "stage": stage,
                    "contracts": data["count"],
                    "total_value": round(data["value"], 2),
                }
            )
        return {
            "total_contracts": len(items),
            "total_annual_value": round(total_value, 2),
            "by_stage": result,
        }

    def savings_report(self) -> dict:
        """Report on negotiation savings achieved."""
        items = self.list_unbound()
        total_original = 0.0
        total_negotiated = 0.0
        total_savings = 0.0
        savings_data: list[dict] = []
        for item in items:
            original = float(item.get("original_value", 0))
            annual = float(item.get("annual_value", 0))
            savings = float(item.get("savings_achieved", 0))
            discount = float(item.get("discount_pct", 0))
            total_original += original
            total_negotiated += annual
            total_savings += savings
            if savings > 0:
                savings_data.append(
                    {
                        "contract_name": item.get("contract_name", ""),
                        "vendor": item.get("vendor", ""),
                        "original_value": round(original, 2),
                        "negotiated_value": round(annual, 2),
                        "savings": round(savings, 2),
                        "discount_pct": discount,
                    }
                )
        savings_data.sort(key=lambda x: x["savings"], reverse=True)
        return {
            "total_original_value": round(total_original, 2),
            "total_negotiated_value": round(total_negotiated, 2),
            "total_savings": round(total_savings, 2),
            "savings_pct": (round(total_savings / total_original * 100, 1) if total_original > 0 else 0.0),
            "top_savings": savings_data[:10],
        }

    def vendor_comparison(self) -> dict:
        """Compare contracts by vendor."""
        items = self.list_unbound()
        by_vendor: dict[str, dict] = {}
        for item in items:
            vendor = item.get("vendor", "unknown")
            value = float(item.get("annual_value", 0))
            rounds = int(item.get("negotiation_rounds", 0))
            if vendor not in by_vendor:
                by_vendor[vendor] = {
                    "contracts": 0,
                    "total_value": 0.0,
                    "rounds": [],
                }
            by_vendor[vendor]["contracts"] += 1
            by_vendor[vendor]["total_value"] += value
            if rounds > 0:
                by_vendor[vendor]["rounds"].append(rounds)
        result: list[dict] = []
        for vendor, data in by_vendor.items():
            avg_rounds = round(sum(data["rounds"]) / len(data["rounds"]), 1) if data["rounds"] else 0.0
            result.append(
                {
                    "vendor": vendor,
                    "contracts": data["contracts"],
                    "total_annual_value": round(data["total_value"], 2),
                    "avg_negotiation_rounds": avg_rounds,
                }
            )
        result.sort(key=lambda x: x["total_annual_value"], reverse=True)
        return {"vendors": result}

    def renewal_calendar(self) -> dict:
        """Track contract renewals and expirations."""
        items = self.list_unbound()
        renewals: list[dict] = []
        auto_renewals = 0
        for item in items:
            expiry = item.get("expiry_date", "")
            auto = item.get("auto_renewal", False)
            if auto:
                auto_renewals += 1
            if expiry:
                renewals.append(
                    {
                        "contract_name": item.get("contract_name", ""),
                        "vendor": item.get("vendor", ""),
                        "expiry_date": expiry,
                        "auto_renewal": auto,
                        "annual_value": float(item.get("annual_value", 0)),
                    }
                )
        renewals.sort(key=lambda x: x["expiry_date"])
        return {
            "total_with_expiry": len(renewals),
            "auto_renewals": auto_renewals,
            "upcoming_renewals": renewals[:15],
        }

    def advance_stage(self, contract_id: str, new_stage: str) -> dict:
        """Advance a contract to the next negotiation stage."""
        valid_stages = {
            "initial",
            "proposal",
            "counter_offer",
            "review",
            "approved",
            "signed",
        }
        if new_stage not in valid_stages:
            raise ValidationError(f"Invalid stage. Must be one of: {valid_stages}")
        with self._guarded_write("advance_stage", contract_id) as items:
            item = next((i for i in items if i["id"] == contract_id), None)
            if not item:
                raise NotFoundError(f"Contract {contract_id} not found")
            item["negotiation_stage"] = new_stage
            item["negotiation_rounds"] = int(item.get("negotiation_rounds", 0)) + 1
            item["updated_at"] = current_timestamp()
        self._audit(
            "advance_stage",
            contract_id,
            {"new_stage": new_stage},
        )
        return item
