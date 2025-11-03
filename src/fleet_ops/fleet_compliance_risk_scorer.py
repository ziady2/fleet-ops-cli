"""Fleet domain module: FleetComplianceRiskScorerManager."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetComplianceRiskScorerManager(BaseManager):
    """Manager for fleet compliance risk scoring and violation impact analysis."""

    COLLECTION_NAME = "fleet_compliance_risk_scorer"

    VIOLATION_WEIGHTS = {
        "hours_of_service": 25,
        "vehicle_maintenance": 20,
        "driver_qualification": 20,
        "hazardous_materials": 15,
        "general_safety": 10,
        "record_keeping": 10,
    }

    SEVERITY_MULTIPLIER = {
        "critical": 3.0,
        "major": 2.0,
        "minor": 1.0,
        "warning": 0.5,
    }

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"vehicle_id", "inspection_date", "violation_category", "severity"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("vehicle_id", "")) > 50:
            raise ValidationError("vehicle_id too long (max 50)")
        if len(data.get("inspection_date", "")) > 30:
            raise ValidationError("inspection_date too long (max 30)")
        if len(data.get("violation_category", "")) > 50:
            raise ValidationError("violation_category too long (max 50)")
        valid_sev = set(self.SEVERITY_MULTIPLIER.keys())
        if data.get("severity") not in valid_sev:
            raise ValidationError(f"severity must be one of {valid_sev}")
        if len(data.get("driver_id", "")) > 50:
            raise ValidationError("driver_id too long (max 50)")
        if len(data.get("description", "")) > 500:
            raise ValidationError("description too long (max 500)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        return {
            "vehicle_id",
            "inspection_date",
            "violation_category",
            "severity",
            "driver_id",
            "description",
            "fine_amount",
            "corrective_action",
            "resolved",
            "resolution_date",
            "inspector_id",
            "notes",
            "tags",
        }

    def calculate_risk_score(self, vehicle_id: str) -> dict:
        """Calculate composite compliance risk score for a vehicle."""
        items = self.list_unbound()
        vehicle_violations = [i for i in items if i.get("vehicle_id") == vehicle_id]
        if not vehicle_violations:
            return {"vehicle_id": vehicle_id, "risk_score": 0, "risk_level": "low", "violation_count": 0}
        total_weighted_score = 0.0
        category_scores: dict[str, float] = {}
        unresolved_count = 0
        for violation in vehicle_violations:
            cat = violation.get("violation_category", "general_safety")
            sev = violation.get("severity", "minor")
            weight = self.VIOLATION_WEIGHTS.get(cat, 10)
            multiplier = self.SEVERITY_MULTIPLIER.get(sev, 1.0)
            score = weight * multiplier
            if not violation.get("resolved", False):
                score *= 1.5
                unresolved_count += 1
            total_weighted_score += score
            category_scores[cat] = category_scores.get(cat, 0) + score
        max_possible = sum(self.VIOLATION_WEIGHTS.values()) * 3.0 * len(vehicle_violations)
        normalized = min(100, (total_weighted_score / max_possible * 100)) if max_possible > 0 else 0
        if normalized >= 75:
            risk_level = "critical"
        elif normalized >= 50:
            risk_level = "high"
        elif normalized >= 25:
            risk_level = "medium"
        else:
            risk_level = "low"
        return {
            "vehicle_id": vehicle_id,
            "risk_score": round(normalized, 2),
            "risk_level": risk_level,
            "violation_count": len(vehicle_violations),
            "unresolved_count": unresolved_count,
            "raw_weighted_score": round(total_weighted_score, 2),
            "category_scores": {k: round(v, 2) for k, v in category_scores.items()},
        }

    def get_fleet_compliance_summary(self) -> dict:
        """Fleet-wide compliance summary with risk distribution."""
        items = self.list_unbound()
        vehicles: dict[str, list[dict]] = {}
        for item in items:
            vid = item.get("vehicle_id", "unknown")
            if vid not in vehicles:
                vehicles[vid] = []
            vehicles[vid].append(item)
        risk_distribution = {"low": 0, "medium": 0, "high": 0, "critical": 0}
        total_fines = 0.0
        for vid, violations in vehicles.items():
            score = self.calculate_risk_score(vid)
            level = score.get("risk_level", "low")
            risk_distribution[level] = risk_distribution.get(level, 0) + 1
            for v in violations:
                fine = v.get("fine_amount", 0)
                if isinstance(fine, (int, float)):
                    total_fines += fine
        unresolved = sum(1 for i in items if not i.get("resolved", False))
        return {
            "total_vehicles_inspected": len(vehicles),
            "total_violations": len(items),
            "unresolved_violations": unresolved,
            "total_fines": round(total_fines, 2),
            "risk_distribution": risk_distribution,
        }

    def get_violations_by_category(self) -> dict[str, int]:
        items = self.list_unbound()
        counts: dict[str, int] = {}
        for item in items:
            cat = item.get("violation_category", "unknown")
            counts[cat] = counts.get(cat, 0) + 1
        return counts

    def resolve_violation(self, violation_id: str, corrective_action: str) -> dict:
        if len(corrective_action) > 500:
            raise ValidationError("Corrective action too long (max 500)")
        with self._guarded_write("resolve_violation", violation_id) as items:
            item = next((i for i in items if i["id"] == violation_id), None)
            if not item:
                raise NotFoundError(f"Violation {violation_id} not found")
            item["resolved"] = True
            item["corrective_action"] = corrective_action
            item["resolution_date"] = current_timestamp()
            item["updated_at"] = current_timestamp()
        self._audit("resolve_violation", violation_id, {"corrective_action": corrective_action})
        return item
