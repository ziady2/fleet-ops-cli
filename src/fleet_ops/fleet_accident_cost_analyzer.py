"""Fleet domain module: FleetAccidentCostAnalyzerManager."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetAccidentCostAnalyzerManager(BaseManager):
    """Manager for fleet accident cost analysis and loss prevention."""

    COLLECTION_NAME = "fleet_accident_cost_analyzer"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"vehicle_id", "accident_date", "severity", "vehicle_damage_cost"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("vehicle_id", "")) > 50:
            raise ValidationError("vehicle_id too long (max 50)")
        if len(data.get("accident_date", "")) > 30:
            raise ValidationError("accident_date too long (max 30)")
        valid_severities = {"minor", "moderate", "major", "total_loss"}
        if data.get("severity") not in valid_severities:
            raise ValidationError(f"severity must be one of {valid_severities}")
        cost = data.get("vehicle_damage_cost", 0)
        if not isinstance(cost, (int, float)) or cost < 0:
            raise ValidationError("vehicle_damage_cost cannot be negative")
        if len(data.get("driver_id", "")) > 50:
            raise ValidationError("driver_id too long (max 50)")
        if len(data.get("location", "")) > 300:
            raise ValidationError("location too long (max 300)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        return {
            "vehicle_id",
            "accident_date",
            "severity",
            "vehicle_damage_cost",
            "medical_cost",
            "legal_cost",
            "downtime_cost",
            "third_party_cost",
            "insurance_payout",
            "deductible_paid",
            "driver_id",
            "location",
            "fault_pct",
            "notes",
            "tags",
        }

    def calculate_total_accident_cost(self, accident_id: str) -> dict:
        """Calculate total cost including all categories."""
        item = self.get(accident_id)
        if not item:
            raise NotFoundError(f"Accident {accident_id} not found")
        cost_fields = {
            "vehicle_damage": item.get("vehicle_damage_cost", 0),
            "medical": item.get("medical_cost", 0),
            "legal": item.get("legal_cost", 0),
            "downtime": item.get("downtime_cost", 0),
            "third_party": item.get("third_party_cost", 0),
        }
        total_direct = 0.0
        breakdown = {}
        for cat, val in cost_fields.items():
            amount = val if isinstance(val, (int, float)) else 0
            breakdown[cat] = round(amount, 2)
            total_direct += amount
        indirect_multiplier = {"minor": 1.5, "moderate": 2.0, "major": 3.0, "total_loss": 4.0}
        severity = item.get("severity", "moderate")
        mult = indirect_multiplier.get(severity, 2.0)
        estimated_indirect = total_direct * (mult - 1)
        total_cost = total_direct + estimated_indirect
        insurance = item.get("insurance_payout", 0)
        deductible = item.get("deductible_paid", 0)
        if not isinstance(insurance, (int, float)):
            insurance = 0
        if not isinstance(deductible, (int, float)):
            deductible = 0
        net_cost = total_cost - insurance + deductible
        fault = item.get("fault_pct", 100)
        if not isinstance(fault, (int, float)):
            fault = 100
        liability_cost = net_cost * (fault / 100)
        return {
            "accident_id": accident_id,
            "severity": severity,
            "cost_breakdown": breakdown,
            "total_direct_cost": round(total_direct, 2),
            "indirect_cost_multiplier": mult,
            "estimated_indirect_cost": round(estimated_indirect, 2),
            "total_cost": round(total_cost, 2),
            "insurance_payout": round(insurance, 2),
            "deductible_paid": round(deductible, 2),
            "net_cost": round(net_cost, 2),
            "fault_pct": fault,
            "liability_cost": round(liability_cost, 2),
        }

    def get_fleet_accident_summary(self) -> dict:
        """Fleet-wide accident cost summary."""
        items = self.list_unbound()
        total_cost = 0.0
        by_severity: dict[str, dict] = {}
        for item in items:
            sev = item.get("severity", "unknown")
            cost = item.get("vehicle_damage_cost", 0)
            if not isinstance(cost, (int, float)):
                cost = 0
            total_cost += cost
            if sev not in by_severity:
                by_severity[sev] = {"count": 0, "total_cost": 0.0}
            by_severity[sev]["count"] += 1
            by_severity[sev]["total_cost"] += cost
        avg = total_cost / len(items) if items else 0
        return {
            "total_accidents": len(items),
            "total_damage_cost": round(total_cost, 2),
            "avg_cost_per_accident": round(avg, 2),
            "by_severity": {
                k: {"count": v["count"], "total_cost": round(v["total_cost"], 2)} for k, v in by_severity.items()
            },
        }

    def get_driver_accident_history(self, driver_id: str) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if i.get("driver_id") == driver_id]

    def settle_claim(self, accident_id: str, insurance_payout: float) -> dict:
        if insurance_payout < 0:
            raise ValidationError("Insurance payout cannot be negative")
        with self._guarded_write("settle_claim", accident_id) as items:
            item = next((i for i in items if i["id"] == accident_id), None)
            if not item:
                raise NotFoundError(f"Accident {accident_id} not found")
            item["insurance_payout"] = insurance_payout
            item["claim_settled"] = True
            item["updated_at"] = current_timestamp()
        self._audit("settle_claim", accident_id, {"insurance_payout": insurance_payout})
        return item
