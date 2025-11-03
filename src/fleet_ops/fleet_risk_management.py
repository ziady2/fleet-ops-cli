"""Fleet risk assessment and mitigation tracking."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetRiskManagementManager(BaseManager):
    """Fleet risk assessment and mitigation tracking."""

    COLLECTION_NAME = "fleet_risks"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"risk_category", "risk_name", "severity"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("risk_name", "")) > 200:
            raise ValidationError("risk_name too long (max 200)")
        if len(data.get("risk_category", "")) > 100:
            raise ValidationError("risk_category too long (max 100)")
        if len(data.get("description", "")) > 2000:
            raise ValidationError("description too long (max 2000)")
        if len(data.get("mitigation_strategy", "")) > 2000:
            raise ValidationError("mitigation_strategy too long (max 2000)")

    def _allowed_fields(self) -> set:
        return {
            "affected_drivers",
            "affected_vehicles",
            "description",
            "impact_score",
            "incident_count",
            "insurance_coverage",
            "last_incident_date",
            "likelihood",
            "mitigation_cost",
            "mitigation_status",
            "mitigation_strategy",
            "notes",
            "owner",
            "residual_risk_score",
            "review_date",
            "risk_category",
            "risk_name",
            "risk_score",
            "severity",
            "tags",
        }

    def risk_heat_map(self) -> dict:
        """Generate risk heat map matrix by severity and likelihood."""
        items = self.list_unbound()
        severity_levels = ["low", "medium", "high", "critical"]
        likelihood_levels = [
            "rare",
            "unlikely",
            "possible",
            "likely",
            "certain",
        ]
        matrix: dict[str, dict[str, int]] = {}
        for sev in severity_levels:
            matrix[sev] = {lik: 0 for lik in likelihood_levels}
        for item in items:
            sev = item.get("severity", "low")
            lik = item.get("likelihood", "possible")
            if sev in matrix and lik in matrix.get(sev, {}):
                matrix[sev][lik] += 1
        high_risk_count = sum(matrix.get("critical", {}).values()) + sum(
            matrix.get("high", {}).get(lk, 0) for lk in ["likely", "certain"]
        )
        return {
            "matrix": matrix,
            "total_risks": len(items),
            "high_risk_count": high_risk_count,
            "risk_distribution": {sev: sum(lik_counts.values()) for sev, lik_counts in matrix.items()},
        }

    def mitigation_effectiveness(self) -> dict:
        """Analyze mitigation strategy effectiveness and ROI."""
        items = self.list_unbound()
        mitigated = 0
        unmitigated = 0
        in_progress = 0
        total_mitigation_cost = 0.0
        risk_reduction: list[dict] = []
        for item in items:
            status = item.get("mitigation_status", "")
            cost = float(item.get("mitigation_cost", 0))
            original = float(item.get("risk_score", 0))
            residual = float(item.get("residual_risk_score", 0))
            if status == "completed":
                mitigated += 1
                total_mitigation_cost += cost
                if original > 0:
                    reduction = round(
                        (original - residual) / original * 100,
                        1,
                    )
                    risk_reduction.append(
                        {
                            "risk_name": item.get("risk_name", ""),
                            "original_score": original,
                            "residual_score": residual,
                            "reduction_pct": reduction,
                            "cost": cost,
                        }
                    )
            elif status == "in_progress":
                in_progress += 1
                total_mitigation_cost += cost
            else:
                unmitigated += 1
        avg_reduction = (
            round(
                sum(r["reduction_pct"] for r in risk_reduction) / len(risk_reduction),
                1,
            )
            if risk_reduction
            else 0.0
        )
        total_points_reduced = sum(r["original_score"] - r["residual_score"] for r in risk_reduction)
        cost_per_point = round(total_mitigation_cost / total_points_reduced, 2) if total_points_reduced > 0 else 0.0
        return {
            "mitigated": mitigated,
            "in_progress": in_progress,
            "unmitigated": unmitigated,
            "total_mitigation_cost": round(total_mitigation_cost, 2),
            "avg_risk_reduction_pct": avg_reduction,
            "cost_per_risk_point_reduced": cost_per_point,
            "top_reductions": sorted(
                risk_reduction,
                key=lambda x: x["reduction_pct"],
                reverse=True,
            )[:5],
        }

    def insurance_gap_analysis(self) -> dict:
        """Identify gaps in insurance coverage for fleet risks."""
        items = self.list_unbound()
        covered = 0
        uncovered = 0
        partially_covered = 0
        uncovered_risks: list[dict] = []
        for item in items:
            coverage = item.get("insurance_coverage", "")
            risk_score = float(item.get("risk_score", 0))
            if coverage == "full":
                covered += 1
            elif coverage == "partial":
                partially_covered += 1
            else:
                uncovered += 1
                uncovered_risks.append(
                    {
                        "risk_name": item.get("risk_name", ""),
                        "severity": item.get("severity", ""),
                        "risk_score": risk_score,
                        "category": item.get("risk_category", ""),
                    }
                )
        uncovered_risks.sort(key=lambda x: x["risk_score"], reverse=True)
        total = len(items)
        return {
            "total_risks": total,
            "fully_covered": covered,
            "partially_covered": partially_covered,
            "uncovered": uncovered,
            "coverage_rate": (round(covered / total * 100, 1) if total > 0 else 0.0),
            "top_uncovered_risks": uncovered_risks[:5],
        }

    def incident_correlation(self) -> dict:
        """Correlate risk categories with incident frequency."""
        items = self.list_unbound()
        categories: dict[str, dict] = {}
        for item in items:
            cat = item.get("risk_category", "unknown")
            incidents = int(item.get("incident_count", 0))
            risk_score = float(item.get("risk_score", 0))
            if cat not in categories:
                categories[cat] = {
                    "total_risks": 0,
                    "total_incidents": 0,
                    "total_risk_score": 0.0,
                }
            categories[cat]["total_risks"] += 1
            categories[cat]["total_incidents"] += incidents
            categories[cat]["total_risk_score"] += risk_score
        result: list[dict] = []
        for cat, data in categories.items():
            avg_score = (
                round(
                    data["total_risk_score"] / data["total_risks"],
                    2,
                )
                if data["total_risks"] > 0
                else 0.0
            )
            incident_rate = (
                round(
                    data["total_incidents"] / data["total_risks"],
                    2,
                )
                if data["total_risks"] > 0
                else 0.0
            )
            correlation = "low"
            if incident_rate > 2 and avg_score > 7:
                correlation = "high"
            elif incident_rate > 1:
                correlation = "moderate"
            result.append(
                {
                    "category": cat,
                    "risks": data["total_risks"],
                    "incidents": data["total_incidents"],
                    "avg_risk_score": avg_score,
                    "incident_rate": incident_rate,
                    "correlation": correlation,
                }
            )
        result.sort(key=lambda x: x["incident_rate"], reverse=True)
        return {"categories": result}

    def mitigate_risk(self, risk_id: str, strategy: str, cost: float) -> dict:
        """Apply a mitigation strategy to a risk."""
        if not strategy or len(strategy) > 2000:
            raise ValidationError("Mitigation strategy required (max 2000 chars)")
        if cost < 0:
            raise ValidationError("Cost cannot be negative")
        with self._guarded_write("mitigate_risk", risk_id) as items:
            item = next((i for i in items if i["id"] == risk_id), None)
            if not item:
                raise NotFoundError(f"Risk {risk_id} not found")
            item["mitigation_strategy"] = strategy
            item["mitigation_cost"] = cost
            item["mitigation_status"] = "in_progress"
            item["updated_at"] = current_timestamp()
        self._audit(
            "mitigate_risk",
            risk_id,
            {"strategy_length": len(strategy), "cost": cost},
        )
        return item
