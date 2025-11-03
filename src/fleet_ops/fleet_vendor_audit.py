"""Fleet vendor audit and evaluation."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetVendorAuditManager(BaseManager):
    """Fleet vendor audit and compliance evaluation."""

    COLLECTION_NAME = "fleet_vendor_audit"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"vendor_id", "audit_type", "audit_date"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("vendor_id", "")) > 100:
            raise ValidationError("vendor_id too long (max 100)")
        if len(data.get("audit_type", "")) > 100:
            raise ValidationError("audit_type too long (max 100)")
        if len(data.get("audit_date", "")) > 20:
            raise ValidationError("audit_date too long (max 20)")

    def _allowed_fields(self) -> set:
        return {
            "audit_date",
            "audit_type",
            "auditor_name",
            "corrective_actions",
            "documentation_score",
            "findings",
            "follow_up_date",
            "notes",
            "overall_score",
            "quality_score",
            "safety_score",
            "service_score",
            "tags",
            "vendor_id",
            "vendor_name",
        }

    def audit_overview(self) -> dict:
        """Overview of vendor audits."""
        items = self.list_unbound()
        scores: list[float] = []
        by_type: dict[str, int] = {}
        for item in items:
            score = float(item.get("overall_score", 0))
            audit_type = item.get("audit_type", "general")
            if score > 0:
                scores.append(score)
            by_type[audit_type] = by_type.get(audit_type, 0) + 1
        return {
            "total_audits": len(items),
            "avg_score": (round(sum(scores) / len(scores), 1) if scores else 0.0),
            "by_audit_type": by_type,
        }

    def vendor_comparison(self) -> dict:
        """Compare vendor audit scores."""
        items = self.list_unbound()
        by_vendor: dict[str, dict] = {}
        for item in items:
            vid = item.get("vendor_id", "unknown")
            score = float(item.get("overall_score", 0))
            quality = float(item.get("quality_score", 0))
            safety = float(item.get("safety_score", 0))
            service = float(item.get("service_score", 0))
            if vid not in by_vendor:
                by_vendor[vid] = {
                    "name": item.get("vendor_name", vid),
                    "audits": 0,
                    "score_sum": 0.0,
                    "quality_sum": 0.0,
                    "safety_sum": 0.0,
                    "service_sum": 0.0,
                }
            by_vendor[vid]["audits"] += 1
            by_vendor[vid]["score_sum"] += score
            by_vendor[vid]["quality_sum"] += quality
            by_vendor[vid]["safety_sum"] += safety
            by_vendor[vid]["service_sum"] += service
        result: list[dict] = []
        for vid, data in by_vendor.items():
            n = data["audits"]
            result.append(
                {
                    "vendor_id": vid,
                    "vendor_name": data["name"],
                    "audits": n,
                    "avg_overall": round(data["score_sum"] / n, 1) if n > 0 else 0.0,
                    "avg_quality": round(data["quality_sum"] / n, 1) if n > 0 else 0.0,
                    "avg_safety": round(data["safety_sum"] / n, 1) if n > 0 else 0.0,
                    "avg_service": round(data["service_sum"] / n, 1) if n > 0 else 0.0,
                }
            )
        result.sort(key=lambda x: x["avg_overall"], reverse=True)
        return {"vendor_rankings": result}

    def findings_summary(self) -> dict:
        """Summarize audit findings."""
        items = self.list_unbound()
        total_findings = 0
        total_actions = 0
        for item in items:
            findings = int(item.get("findings", 0))
            actions = int(item.get("corrective_actions", 0))
            total_findings += findings
            total_actions += actions
        return {
            "total_findings": total_findings,
            "total_corrective_actions": total_actions,
            "avg_findings_per_audit": (round(total_findings / len(items), 1) if items else 0.0),
        }

    def documentation_analysis(self) -> dict:
        """Analyze vendor documentation compliance."""
        items = self.list_unbound()
        doc_scores: list[dict] = []
        for item in items:
            doc = float(item.get("documentation_score", 0))
            if doc > 0:
                doc_scores.append(
                    {
                        "vendor_id": item.get("vendor_id", ""),
                        "documentation_score": round(doc, 1),
                        "audit_date": item.get("audit_date", ""),
                    }
                )
        doc_scores.sort(key=lambda x: x["documentation_score"])
        return {"documentation_scores": doc_scores}

    def close_audit(self, audit_id: str, final_score: float) -> dict:
        """Close an audit with a final score."""
        if final_score < 0 or final_score > 100:
            raise ValidationError("Score must be between 0 and 100")
        with self._guarded_write("close_audit", audit_id) as items:
            item = next((i for i in items if i["id"] == audit_id), None)
            if not item:
                raise NotFoundError(f"Audit {audit_id} not found")
            item["overall_score"] = final_score
            item["updated_at"] = current_timestamp()
        self._audit("close_audit", audit_id, {"final_score": final_score})
        return item
