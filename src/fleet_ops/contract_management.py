"""Fleet operations contract management module."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .validators import sanitize_text


class ContractManager(BaseManager):
    """Manager for contracts operations."""

    COLLECTION_NAME = "contracts"

    def _validate_data(self, data: dict) -> None:
        """Validate required fields and string lengths."""
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"client_id", "contract_number", "contract_value", "end_date", "start_date"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("contract_number", "")) > 50:
            raise ValidationError("contract_number too long (max 50)")
        if len(data.get("client_id", "")) > 100:
            raise ValidationError("client_id too long (max 100)")
        if len(data.get("contract_type", "")) > 100:
            raise ValidationError("contract_type too long (max 100)")

    def _allowed_fields(self) -> set[str]:
        """Fields allowed in update operations."""
        return {
            "auto_renew",
            "client_id",
            "contract_number",
            "contract_type",
            "contract_value",
            "end_date",
            "notes",
            "payment_frequency",
            "penalty_clauses",
            "renewal_notice_days",
            "sla_requirements",
            "start_date",
            "tags",
        }

    def check_sla_compliance(self, contract_id: str, metrics: dict) -> dict:
        """Evaluate SLA compliance against contract requirements."""
        contract = self.get(contract_id)
        if not contract:
            raise NotFoundError(f"Contract {contract_id} not found")
        sla_reqs = contract.get("sla_requirements", {})
        if not isinstance(sla_reqs, dict):
            sla_reqs = {}
        results: list[dict] = []
        all_met = True
        for metric_name, threshold in sla_reqs.items():
            actual = metrics.get(metric_name)
            if actual is None:
                results.append({"metric": metric_name, "threshold": threshold, "actual": None, "met": False})
                all_met = False
                continue
            met = float(actual) >= float(threshold)
            if not met:
                all_met = False
            results.append(
                {
                    "metric": metric_name,
                    "threshold": threshold,
                    "actual": actual,
                    "met": met,
                    "gap": round(float(threshold) - float(actual), 2) if not met else 0,
                }
            )
        return {
            "contract_id": contract_id,
            "overall_compliant": all_met,
            "metrics_checked": len(results),
            "metrics_met": sum(1 for r in results if r["met"]),
            "details": results,
        }

    def calculate_penalty(self, contract_id: str, breach_type: str) -> dict:
        """Calculate penalty amount for a specific contract breach."""
        if len(breach_type) > 200:
            raise ValidationError("breach_type too long (max 200)")
        contract = self.get(contract_id)
        if not contract:
            raise NotFoundError(f"Contract {contract_id} not found")
        penalty_clauses = contract.get("penalty_clauses", {})
        if not isinstance(penalty_clauses, dict):
            penalty_clauses = {}
        contract_value = float(contract.get("contract_value", 0))
        clause = penalty_clauses.get(breach_type, {})
        if not clause:
            return {"contract_id": contract_id, "breach_type": breach_type, "penalty": 0, "clause_found": False}
        penalty_type = clause.get("type", "fixed")
        if penalty_type == "percentage":
            rate = float(clause.get("rate", 0))
            penalty = contract_value * (rate / 100)
        elif penalty_type == "per_incident":
            amount = float(clause.get("amount", 0))
            penalty = amount
        else:
            penalty = float(clause.get("amount", 0))
        cap = float(clause.get("cap", float("inf")))
        penalty = min(penalty, cap)
        return {
            "contract_id": contract_id,
            "breach_type": breach_type,
            "clause_found": True,
            "penalty_type": penalty_type,
            "penalty": round(penalty, 2),
            "cap": cap if cap < float("inf") else None,
        }

    def forecast_renewals(self, within_days: int = 90) -> list[dict]:
        """Get contracts coming up for renewal within a window."""
        import datetime

        items = self.list_unbound()
        now = datetime.datetime.now(datetime.timezone.utc)
        threshold = now + datetime.timedelta(days=within_days)
        upcoming = []
        for contract in items:
            try:
                end_dt = datetime.datetime.fromisoformat(contract.get("end_date", "").replace("Z", "+00:00"))
            except (ValueError, TypeError):
                continue
            if end_dt > threshold or end_dt < now:
                continue
            notice_days = int(contract.get("renewal_notice_days", 30))
            notice_deadline = end_dt - datetime.timedelta(days=notice_days)
            days_to_end = (end_dt - now).days
            days_to_notice = max(0, (notice_deadline - now).days)
            upcoming.append(
                {
                    "contract_id": contract["id"],
                    "contract_number": contract.get("contract_number"),
                    "client_id": contract.get("client_id"),
                    "end_date": contract.get("end_date"),
                    "days_to_end": days_to_end,
                    "notice_deadline_days": days_to_notice,
                    "auto_renew": contract.get("auto_renew", False),
                    "contract_value": float(contract.get("contract_value", 0)),
                }
            )
        return sorted(upcoming, key=lambda x: x["days_to_end"])

    def calculate_revenue_forecast(self, months_ahead: int = 12) -> dict:
        """Forecast revenue from active contracts."""
        import datetime

        items = self.list_unbound()
        now = datetime.datetime.now(datetime.timezone.utc)
        monthly_forecast: dict[str, float] = {}
        for i in range(months_ahead):
            month_dt = now + datetime.timedelta(days=i * 30)
            key = month_dt.strftime("%Y-%m")
            monthly_forecast[key] = 0.0
        for contract in items:
            try:
                start = datetime.datetime.fromisoformat(contract.get("start_date", "").replace("Z", "+00:00"))
                end = datetime.datetime.fromisoformat(contract.get("end_date", "").replace("Z", "+00:00"))
            except (ValueError, TypeError):
                continue
            value = float(contract.get("contract_value", 0))
            months_total = max(1, (end.year - start.year) * 12 + (end.month - start.month))
            monthly_value = value / months_total
            freq = contract.get("payment_frequency", "monthly")
            if freq == "quarterly":
                monthly_value = value / max(1, months_total // 3) / 3
            elif freq == "annual":
                monthly_value = value / max(1, months_total // 12) / 12
            for key in monthly_forecast:
                month_start = datetime.datetime.strptime(key, "%Y-%m").replace(day=1, tzinfo=datetime.timezone.utc)
                if start <= month_start <= end:
                    monthly_forecast[key] += monthly_value
        return {
            "months_ahead": months_ahead,
            "monthly_forecast": {k: round(v, 2) for k, v in monthly_forecast.items()},
            "total_forecast": round(sum(monthly_forecast.values()), 2),
        }

    def renew_contract(self, contract_id: str, new_end_date: str, rate_adjustment_pct: float = 0) -> dict:
        """Renew a contract with optional rate adjustment."""
        if len(new_end_date) > 50:
            raise ValidationError("new_end_date too long (max 50)")
        if abs(rate_adjustment_pct) > 50:
            raise ValidationError("Rate adjustment cannot exceed +/-50%")
        from .utils import current_timestamp

        with self._guarded_write("renew_contract", contract_id) as items:
            contract = next((c for c in items if c["id"] == contract_id), None)
            if not contract:
                raise NotFoundError(f"Contract {contract_id} not found")
            old_end = contract.get("end_date")
            old_value = float(contract.get("contract_value", 0))
            contract["start_date"] = old_end
            contract["end_date"] = new_end_date
            new_value = old_value * (1 + rate_adjustment_pct / 100)
            contract["contract_value"] = round(new_value, 2)
            contract["renewal_count"] = int(contract.get("renewal_count", 0)) + 1
            contract["last_renewed_at"] = current_timestamp()
            contract["updated_at"] = current_timestamp()
        self._audit(
            "renew_contract",
            contract_id,
            {
                "old_end": old_end,
                "new_end": new_end_date,
                "rate_adjustment": rate_adjustment_pct,
                "new_value": contract["contract_value"],
            },
        )
        return contract
