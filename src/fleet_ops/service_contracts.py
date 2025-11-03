"""Vehicle and fleet service contract management."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class ServiceContractsManager(BaseManager):
    """Vehicle and fleet service contract management."""

    COLLECTION_NAME = "service_contracts"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"start_date", "service_type", "provider", "contract_number"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("contract_number", "")) > 50:
            raise ValidationError("contract_number too long (max 50)")
        if len(data.get("provider", "")) > 200:
            raise ValidationError("provider too long (max 200)")
        if len(data.get("service_type", "")) > 100:
            raise ValidationError("service_type too long (max 100)")
        if len(data.get("contact_name", "")) > 200:
            raise ValidationError("contact_name too long (max 200)")
        if len(data.get("contact_email", "")) > 200:
            raise ValidationError("contact_email too long (max 200)")

    def _allowed_fields(self) -> set:
        return {
            "annual_cost",
            "auto_renew",
            "cancellation_fee",
            "claims_used",
            "contact_email",
            "contact_name",
            "contact_phone",
            "contract_number",
            "coverage_type",
            "deductible",
            "end_date",
            "max_claims",
            "monthly_cost",
            "notes",
            "payment_terms",
            "provider",
            "service_type",
            "sla_resolution_hours",
            "sla_response_hours",
            "start_date",
            "tags",
            "vehicle_ids",
        }

    def contract_cost_summary(self) -> dict:
        """Compute contract cost summary."""

        items = self.list_unbound()
        total_monthly = 0.0
        total_annual = 0.0
        by_type: dict[str, dict] = {}
        by_provider: dict[str, float] = {}
        active = 0
        expired = 0
        from datetime import datetime

        now = datetime.utcnow().isoformat()
        for item in items:
            monthly = float(item.get("monthly_cost", 0))
            annual = float(item.get("annual_cost", 0)) or monthly * 12
            end = item.get("end_date", "")
            stype = item.get("service_type", "unknown")
            provider = item.get("provider", "unknown")
            if end and end < now:
                expired += 1
            else:
                active += 1
                total_monthly += monthly
                total_annual += annual
            if stype not in by_type:
                by_type[stype] = {"count": 0, "annual_cost": 0.0}
            by_type[stype]["count"] += 1
            by_type[stype]["annual_cost"] += annual
            by_provider[provider] = by_provider.get(provider, 0) + annual
        for data in by_type.values():
            data["annual_cost"] = round(data["annual_cost"], 2)
        return {
            "active_contracts": active,
            "expired_contracts": expired,
            "total_monthly_cost": round(total_monthly, 2),
            "total_annual_cost": round(total_annual, 2),
            "by_service_type": by_type,
            "by_provider": {k: round(v, 2) for k, v in by_provider.items()},
        }

    def sla_compliance_report(self) -> dict:
        """Compute sla compliance report."""

        items = self.list_unbound()
        contracts_with_sla = 0
        meets_response = 0
        meets_resolution = 0
        for item in items:
            response_sla = float(item.get("sla_response_hours", 0))
            resolution_sla = float(item.get("sla_resolution_hours", 0))
            if response_sla > 0 or resolution_sla > 0:
                contracts_with_sla += 1
                if response_sla <= 4:
                    meets_response += 1
                if resolution_sla <= 24:
                    meets_resolution += 1
        response_rate = round(meets_response / contracts_with_sla * 100, 1) if contracts_with_sla > 0 else 0.0
        resolution_rate = round(meets_resolution / contracts_with_sla * 100, 1) if contracts_with_sla > 0 else 0.0
        return {
            "contracts_with_sla": contracts_with_sla,
            "response_sla_compliance_pct": response_rate,
            "resolution_sla_compliance_pct": resolution_rate,
            "avg_response_sla": (
                round(sum(float(i.get("sla_response_hours", 0)) for i in items) / len(items), 1) if items else 0.0
            ),
            "avg_resolution_sla": (
                round(sum(float(i.get("sla_resolution_hours", 0)) for i in items) / len(items), 1) if items else 0.0
            ),
        }

    def renewal_forecast(self, months_ahead: int = 3) -> dict:
        """Compute renewal forecast."""

        from datetime import datetime, timedelta

        items = self.list_unbound()
        now = datetime.utcnow()
        cutoff = (now + timedelta(days=months_ahead * 30)).isoformat()
        now_str = now.isoformat()
        upcoming: list[dict] = []
        total_renewal_cost = 0.0
        for item in items:
            end = item.get("end_date", "")
            if end and now_str <= end <= cutoff:
                annual = float(item.get("annual_cost", 0)) or float(item.get("monthly_cost", 0)) * 12
                cancel_fee = float(item.get("cancellation_fee", 0))
                auto = item.get("auto_renew", False)
                days_left = max(0, (datetime.fromisoformat(end) - now).days)
                upcoming.append(
                    {
                        "contract_id": item["id"],
                        "contract_number": item.get("contract_number", ""),
                        "provider": item.get("provider", ""),
                        "end_date": end,
                        "days_remaining": days_left,
                        "annual_cost": annual,
                        "auto_renew": auto,
                        "cancellation_fee": cancel_fee,
                    }
                )
                total_renewal_cost += annual
        upcoming.sort(key=lambda x: x["days_remaining"])
        return {
            "months_ahead": months_ahead,
            "contracts_expiring": len(upcoming),
            "total_renewal_cost": round(total_renewal_cost, 2),
            "auto_renew_count": sum(1 for u in upcoming if u["auto_renew"]),
            "upcoming": upcoming,
        }

    def claims_utilization(self) -> dict:
        """Compute claims utilization."""

        items = self.list_unbound()
        under_utilized: list[dict] = []
        over_utilized: list[dict] = []
        total_max = 0
        total_used = 0
        for item in items:
            max_claims = int(item.get("max_claims", 0))
            used = int(item.get("claims_used", 0))
            if max_claims > 0:
                total_max += max_claims
                total_used += used
                utilization = round(used / max_claims * 100, 1)
                entry = {
                    "contract_id": item["id"],
                    "provider": item.get("provider", ""),
                    "max_claims": max_claims,
                    "claims_used": used,
                    "utilization_pct": utilization,
                    "remaining": max_claims - used,
                }
                if utilization < 30:
                    under_utilized.append(entry)
                elif utilization > 90:
                    over_utilized.append(entry)
        overall = round(total_used / total_max * 100, 1) if total_max > 0 else 0.0
        return {
            "overall_utilization_pct": overall,
            "total_max_claims": total_max,
            "total_claims_used": total_used,
            "under_utilized_contracts": len(under_utilized),
            "over_utilized_contracts": len(over_utilized),
            "under_utilized": under_utilized,
            "over_utilized": over_utilized,
        }

    def renew_contract(self, contract_id: str, new_end_date: str, new_annual_cost: float) -> dict:
        """Compute renew contract."""

        if not new_end_date:
            raise ValidationError("New end date is required")
        if new_annual_cost < 0:
            raise ValidationError("Annual cost cannot be negative")
        with self._guarded_write("renew_contract", contract_id) as items:
            item = next((i for i in items if i["id"] == contract_id), None)
            if not item:
                raise NotFoundError(f"Contract {contract_id} not found")
            old_end = item.get("end_date", "")
            item["end_date"] = new_end_date
            item["annual_cost"] = new_annual_cost
            item["monthly_cost"] = round(new_annual_cost / 12, 2)
            item["claims_used"] = 0
            item["updated_at"] = current_timestamp()
        self._audit(
            "renew_contract",
            contract_id,
            {
                "old_end_date": old_end,
                "new_end_date": new_end_date,
                "new_annual_cost": new_annual_cost,
            },
        )
        return item
