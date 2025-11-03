"""Fleet compliance auditing and regulatory tracking."""

from .base_manager import BaseManager
from .exceptions import ValidationError
from .validators import sanitize_text


class FleetComplianceAuditManager(BaseManager):
    """Fleet compliance auditing and regulatory tracking."""

    COLLECTION_NAME = "compliance_audits"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"auditor_name", "audit_date", "audit_type", "scope"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("audit_type", "")) > 100:
            raise ValidationError("audit_type too long (max 100)")
        if len(data.get("scope", "")) > 500:
            raise ValidationError("scope too long (max 500)")
        if len(data.get("auditor_name", "")) > 200:
            raise ValidationError("auditor_name too long (max 200)")
        if len(data.get("regulation_reference", "")) > 200:
            raise ValidationError("regulation_reference too long (max 200)")

    def _allowed_fields(self) -> set:
        return {
            "audit_date",
            "audit_type",
            "auditor_name",
            "completion_date",
            "corrective_actions",
            "cost",
            "critical_findings",
            "due_date",
            "duration_hours",
            "findings_count",
            "major_findings",
            "minor_findings",
            "next_audit_date",
            "notes",
            "observations",
            "passed",
            "regulation_reference",
            "regulatory_body",
            "scope",
            "score",
            "tags",
        }

    def compliance_score_trend(self) -> dict:
        """Compute compliance score trend."""

        items = self.list_unbound()
        scores_by_period: dict[str, list[float]] = {}
        for item in items:
            date = item.get("audit_date", "")
            score = item.get("score")
            if date and score is not None:
                period = date[:7]
                if period not in scores_by_period:
                    scores_by_period[period] = []
                scores_by_period[period].append(float(score))
        trend: list[dict] = []
        sorted_periods = sorted(scores_by_period.keys())
        prev_avg = 0.0
        for period in sorted_periods:
            scores = scores_by_period[period]
            avg = round(sum(scores) / len(scores), 1)
            change = round(avg - prev_avg, 1) if prev_avg > 0 else 0.0
            trend.append(
                {
                    "period": period,
                    "avg_score": avg,
                    "audit_count": len(scores),
                    "min_score": round(min(scores), 1),
                    "max_score": round(max(scores), 1),
                    "change": change,
                }
            )
            prev_avg = avg
        overall_avg = 0.0
        all_scores = [s for scores in scores_by_period.values() for s in scores]
        if all_scores:
            overall_avg = round(sum(all_scores) / len(all_scores), 1)
        return {
            "trend": trend,
            "overall_average": overall_avg,
            "total_audits": len(items),
            "improving": (
                len(trend) >= 2 and trend[-1]["avg_score"] > trend[-2]["avg_score"] if len(trend) >= 2 else False
            ),
        }

    def findings_severity_matrix(self) -> dict:
        """Compute findings severity matrix."""

        items = self.list_unbound()
        total_critical = 0
        total_major = 0
        total_minor = 0
        total_observations = 0
        by_type: dict[str, dict[str, int]] = {}
        for item in items:
            critical = int(item.get("critical_findings", 0))
            major = int(item.get("major_findings", 0))
            minor = int(item.get("minor_findings", 0))
            obs = int(item.get("observations", 0))
            total_critical += critical
            total_major += major
            total_minor += minor
            total_observations += obs
            atype = item.get("audit_type", "unknown")
            if atype not in by_type:
                by_type[atype] = {"critical": 0, "major": 0, "minor": 0, "observations": 0}
            by_type[atype]["critical"] += critical
            by_type[atype]["major"] += major
            by_type[atype]["minor"] += minor
            by_type[atype]["observations"] += obs
        total_findings = total_critical + total_major + total_minor
        weighted_score = total_critical * 10 + total_major * 5 + total_minor * 1
        return {
            "total_findings": total_findings,
            "critical": total_critical,
            "major": total_major,
            "minor": total_minor,
            "observations": total_observations,
            "weighted_risk_score": weighted_score,
            "risk_level": (
                "critical"
                if weighted_score > 100
                else "high" if weighted_score > 50 else "moderate" if weighted_score > 20 else "low"
            ),
            "by_audit_type": by_type,
        }

    def corrective_action_tracker(self) -> dict:
        """Compute corrective action tracker."""

        from datetime import datetime

        items = self.list_unbound()
        now = datetime.utcnow().isoformat()
        open_actions = 0
        completed = 0
        overdue = 0
        total_cost = 0.0
        for item in items:
            actions = int(item.get("corrective_actions", 0))
            completion = item.get("completion_date", "")
            due = item.get("due_date", "")
            cost = float(item.get("cost", 0))
            total_cost += cost
            if completion:
                completed += actions
            elif due and due < now:
                overdue += actions
            else:
                open_actions += actions
        total = open_actions + completed + overdue
        completion_rate = round(completed / total * 100, 1) if total > 0 else 0.0
        return {
            "total_actions": total,
            "completed": completed,
            "open": open_actions,
            "overdue": overdue,
            "completion_rate": completion_rate,
            "total_remediation_cost": round(total_cost, 2),
            "overdue_risk": "high" if overdue > 5 else "moderate" if overdue > 0 else "low",
        }

    def audit_cost_analysis(self) -> dict:
        """Compute audit cost analysis."""

        items = self.list_unbound()
        total_cost = 0.0
        total_hours = 0.0
        by_type: dict[str, dict] = {}
        for item in items:
            cost = float(item.get("cost", 0))
            hours = float(item.get("duration_hours", 0))
            total_cost += cost
            total_hours += hours
            atype = item.get("audit_type", "unknown")
            if atype not in by_type:
                by_type[atype] = {"count": 0, "cost": 0.0, "hours": 0.0}
            by_type[atype]["count"] += 1
            by_type[atype]["cost"] += cost
            by_type[atype]["hours"] += hours
        for data in by_type.values():
            count = data["count"]
            data["avg_cost"] = round(data["cost"] / count, 2) if count > 0 else 0.0
            data["avg_hours"] = round(data["hours"] / count, 1) if count > 0 else 0.0
            data["cost_per_hour"] = round(data["cost"] / data["hours"], 2) if data["hours"] > 0 else 0.0
        return {
            "total_audits": len(items),
            "total_cost": round(total_cost, 2),
            "total_hours": round(total_hours, 1),
            "avg_cost_per_audit": round(total_cost / len(items), 2) if items else 0.0,
            "cost_per_hour": round(total_cost / total_hours, 2) if total_hours > 0 else 0.0,
            "by_type": by_type,
        }

    def regulatory_gap_report(self) -> dict:
        """Compute regulatory gap report."""

        items = self.list_unbound()
        regulations: dict[str, dict] = {}
        for item in items:
            reg = item.get("regulation_reference", "unspecified")
            passed = item.get("passed", False)
            if reg not in regulations:
                regulations[reg] = {"audits": 0, "passed": 0, "failed": 0, "latest_score": 0.0}
            regulations[reg]["audits"] += 1
            if passed:
                regulations[reg]["passed"] += 1
            else:
                regulations[reg]["failed"] += 1
            score = item.get("score")
            if score is not None:
                regulations[reg]["latest_score"] = float(score)
        gaps: list[dict] = []
        for reg, data in regulations.items():
            pass_rate = round(data["passed"] / data["audits"] * 100, 1) if data["audits"] > 0 else 0.0
            if pass_rate < 100:
                gaps.append(
                    {
                        "regulation": reg,
                        "pass_rate": pass_rate,
                        "failed_audits": data["failed"],
                        "latest_score": data["latest_score"],
                        "priority": "critical" if pass_rate < 50 else "high" if pass_rate < 75 else "medium",
                    }
                )
        gaps.sort(key=lambda x: x["pass_rate"])
        return {
            "total_regulations_tracked": len(regulations),
            "regulations_with_gaps": len(gaps),
            "gaps": gaps,
            "fully_compliant_count": len(regulations) - len(gaps),
        }
