"""Fleet compliance scoring and rating."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetComplianceScoringManager(BaseManager):
    """Fleet compliance scoring and regulatory rating."""

    COLLECTION_NAME = "fleet_compliance_scoring"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"entity_id", "compliance_area", "scoring_period"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("entity_id", "")) > 100:
            raise ValidationError("entity_id too long (max 100)")
        if len(data.get("compliance_area", "")) > 100:
            raise ValidationError("compliance_area too long (max 100)")
        if len(data.get("scoring_period", "")) > 50:
            raise ValidationError("scoring_period too long (max 50)")

    def _allowed_fields(self) -> set:
        return {
            "audit_findings_count",
            "compliance_area",
            "corrective_actions_open",
            "corrective_actions_total",
            "entity_id",
            "entity_type",
            "last_audit_date",
            "notes",
            "overall_score",
            "regulatory_body",
            "risk_rating",
            "scoring_period",
            "sub_scores",
            "tags",
            "violations_count",
        }

    def scoring_overview(self) -> dict:
        """Overview of compliance scores."""
        items = self.list_unbound()
        scores: list[float] = []
        by_area: dict[str, dict] = {}
        by_risk: dict[str, int] = {}
        for item in items:
            score = float(item.get("overall_score", 0))
            area = item.get("compliance_area", "general")
            risk = item.get("risk_rating", "unrated")
            if score > 0:
                scores.append(score)
            if area not in by_area:
                by_area[area] = {"count": 0, "score_sum": 0.0}
            by_area[area]["count"] += 1
            by_area[area]["score_sum"] += score
            by_risk[risk] = by_risk.get(risk, 0) + 1
        result: list[dict] = []
        for area, data in by_area.items():
            avg = round(data["score_sum"] / data["count"], 1) if data["count"] > 0 else 0.0
            result.append(
                {
                    "area": area,
                    "entities": data["count"],
                    "avg_score": avg,
                }
            )
        return {
            "total_entities": len(items),
            "avg_overall_score": (round(sum(scores) / len(scores), 1) if scores else 0.0),
            "by_area": result,
            "by_risk_rating": by_risk,
        }

    def violation_analysis(self) -> dict:
        """Analyze compliance violations."""
        items = self.list_unbound()
        total_violations = 0
        violators: list[dict] = []
        for item in items:
            count = int(item.get("violations_count", 0))
            total_violations += count
            if count > 0:
                violators.append(
                    {
                        "entity_id": item.get("entity_id", ""),
                        "area": item.get("compliance_area", ""),
                        "violations": count,
                        "score": float(item.get("overall_score", 0)),
                    }
                )
        violators.sort(key=lambda x: x["violations"], reverse=True)
        return {
            "total_violations": total_violations,
            "entities_with_violations": len(violators),
            "worst_violators": violators[:10],
        }

    def corrective_action_status(self) -> dict:
        """Check status of corrective actions."""
        items = self.list_unbound()
        total_open = 0
        total_closed = 0
        for item in items:
            open_actions = int(item.get("corrective_actions_open", 0))
            total_actions = int(item.get("corrective_actions_total", 0))
            total_open += open_actions
            total_closed += total_actions - open_actions
        closure_rate = (
            round(total_closed / (total_open + total_closed) * 100, 1) if (total_open + total_closed) > 0 else 0.0
        )
        return {
            "total_open_actions": total_open,
            "total_closed_actions": total_closed,
            "closure_rate_pct": closure_rate,
        }

    def audit_findings_report(self) -> dict:
        """Report on audit findings."""
        items = self.list_unbound()
        total_findings = 0
        by_area: dict[str, int] = {}
        for item in items:
            findings = int(item.get("audit_findings_count", 0))
            area = item.get("compliance_area", "general")
            total_findings += findings
            by_area[area] = by_area.get(area, 0) + findings
        return {
            "total_findings": total_findings,
            "by_area": by_area,
        }

    def update_score(self, record_id: str, score: float) -> dict:
        """Update a compliance score."""
        if score < 0 or score > 100:
            raise ValidationError("Score must be between 0 and 100")
        with self._guarded_write("update_score", record_id) as items:
            item = next((i for i in items if i["id"] == record_id), None)
            if not item:
                raise NotFoundError(f"Entity {record_id} not found")
            item["overall_score"] = score
            if score >= 90:
                item["risk_rating"] = "low"
            elif score >= 70:
                item["risk_rating"] = "medium"
            else:
                item["risk_rating"] = "high"
            item["updated_at"] = current_timestamp()
        self._audit("update_score", record_id, {"score": score})
        return item
