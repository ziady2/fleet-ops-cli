"""Fleet SLA management and monitoring."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetSlaManagementManager(BaseManager):
    """Fleet SLA management, monitoring and compliance."""

    COLLECTION_NAME = "fleet_sla_management"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"sla_name", "customer_id", "service_level"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("sla_name", "")) > 300:
            raise ValidationError("sla_name too long (max 300)")
        if len(data.get("customer_id", "")) > 100:
            raise ValidationError("customer_id too long (max 100)")
        if len(data.get("service_level", "")) > 50:
            raise ValidationError("service_level too long (max 50)")

    def _allowed_fields(self) -> set:
        return {
            "breach_count",
            "compliance_pct",
            "contract_value",
            "customer_id",
            "delivery_target_hours",
            "effective_date",
            "expiry_date",
            "max_response_time_min",
            "notes",
            "on_time_deliveries",
            "penalty_amount",
            "service_level",
            "sla_name",
            "tags",
            "target_uptime_pct",
            "total_deliveries",
            "total_penalties_paid",
        }

    def sla_compliance_overview(self) -> dict:
        """Overview of SLA compliance across customers."""
        items = self.list_unbound()
        total_compliant = 0
        total_breaches = 0
        total_penalties = 0.0
        by_level: dict[str, dict] = {}
        for item in items:
            compliance = float(item.get("compliance_pct", 0))
            breaches = int(item.get("breach_count", 0))
            penalties = float(item.get("total_penalties_paid", 0))
            level = item.get("service_level", "standard")
            if compliance >= 95:
                total_compliant += 1
            total_breaches += breaches
            total_penalties += penalties
            if level not in by_level:
                by_level[level] = {
                    "count": 0,
                    "compliant": 0,
                    "breaches": 0,
                }
            by_level[level]["count"] += 1
            if compliance >= 95:
                by_level[level]["compliant"] += 1
            by_level[level]["breaches"] += breaches
        level_summary: list[dict] = []
        for level, data in by_level.items():
            level_summary.append(
                {
                    "service_level": level,
                    "sla_count": data["count"],
                    "compliance_rate": (
                        round(data["compliant"] / data["count"] * 100, 1) if data["count"] > 0 else 0.0
                    ),
                    "total_breaches": data["breaches"],
                }
            )
        total = len(items)
        return {
            "total_slas": total,
            "compliant_pct": (round(total_compliant / total * 100, 1) if total > 0 else 0.0),
            "total_breaches": total_breaches,
            "total_penalties": round(total_penalties, 2),
            "by_service_level": level_summary,
        }

    def delivery_performance(self) -> dict:
        """Analyze delivery performance against SLA targets."""
        items = self.list_unbound()
        performance_data: list[dict] = []
        total_on_time = 0
        total_deliveries = 0
        for item in items:
            on_time = int(item.get("on_time_deliveries", 0))
            total = int(item.get("total_deliveries", 0))
            target = float(item.get("delivery_target_hours", 0))
            total_on_time += on_time
            total_deliveries += total
            on_time_pct = round(on_time / total * 100, 1) if total > 0 else 0.0
            performance_data.append(
                {
                    "customer_id": item.get("customer_id", ""),
                    "sla_name": item.get("sla_name", ""),
                    "on_time_pct": on_time_pct,
                    "target_hours": target,
                    "total_deliveries": total,
                }
            )
        performance_data.sort(key=lambda x: x["on_time_pct"])
        fleet_on_time = round(total_on_time / total_deliveries * 100, 1) if total_deliveries > 0 else 0.0
        return {
            "fleet_on_time_pct": fleet_on_time,
            "total_deliveries": total_deliveries,
            "worst_performing": performance_data[:5],
        }

    def penalty_analysis(self) -> dict:
        """Analyze SLA penalties and financial impact."""
        items = self.list_unbound()
        total_penalties = 0.0
        total_contract_value = 0.0
        penalty_items: list[dict] = []
        for item in items:
            penalty = float(item.get("total_penalties_paid", 0))
            contract_val = float(item.get("contract_value", 0))
            breaches = int(item.get("breach_count", 0))
            total_penalties += penalty
            total_contract_value += contract_val
            if penalty > 0:
                penalty_items.append(
                    {
                        "customer_id": item.get("customer_id", ""),
                        "sla_name": item.get("sla_name", ""),
                        "penalties_paid": round(penalty, 2),
                        "contract_value": round(contract_val, 2),
                        "penalty_pct": (round(penalty / contract_val * 100, 1) if contract_val > 0 else 0.0),
                        "breaches": breaches,
                    }
                )
        penalty_items.sort(key=lambda x: x["penalties_paid"], reverse=True)
        return {
            "total_penalties": round(total_penalties, 2),
            "total_contract_value": round(total_contract_value, 2),
            "penalty_ratio_pct": (
                round(total_penalties / total_contract_value * 100, 2) if total_contract_value > 0 else 0.0
            ),
            "top_penalty_slas": penalty_items[:10],
        }

    def response_time_tracking(self) -> dict:
        """Track response times against SLA targets."""
        items = self.list_unbound()
        by_level: dict[str, list[float]] = {}
        for item in items:
            level = item.get("service_level", "standard")
            max_rt = float(item.get("max_response_time_min", 0))
            if max_rt > 0:
                if level not in by_level:
                    by_level[level] = []
                by_level[level].append(max_rt)
        result: list[dict] = []
        for level, times in by_level.items():
            result.append(
                {
                    "service_level": level,
                    "avg_max_response_min": round(sum(times) / len(times), 1),
                    "min_response_min": round(min(times), 1),
                    "max_response_min": round(max(times), 1),
                    "sla_count": len(times),
                }
            )
        return {"response_times": result}

    def record_breach(self, sla_id: str, penalty: float) -> dict:
        """Record an SLA breach with penalty."""
        if penalty < 0:
            raise ValidationError("Penalty cannot be negative")
        with self._guarded_write("record_breach", sla_id) as items:
            item = next((i for i in items if i["id"] == sla_id), None)
            if not item:
                raise NotFoundError(f"SLA {sla_id} not found")
            current_breaches = int(item.get("breach_count", 0))
            current_penalties = float(item.get("total_penalties_paid", 0))
            item["breach_count"] = current_breaches + 1
            item["total_penalties_paid"] = round(current_penalties + penalty, 2)
            item["updated_at"] = current_timestamp()
        self._audit(
            "record_breach",
            sla_id,
            {"penalty": penalty},
        )
        return item
