"""Fleet quality assurance and inspection management."""

from datetime import datetime

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetQualityAssuranceManager(BaseManager):
    """Fleet quality assurance and inspection management."""

    COLLECTION_NAME = "quality_assurance"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"inspection_type", "inspector_name", "vehicle_id"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("inspection_type", "")) > 100:
            raise ValidationError("inspection_type too long (max 100)")
        if len(data.get("inspector_name", "")) > 200:
            raise ValidationError("inspector_name too long (max 200)")
        if len(data.get("vehicle_id", "")) > 100:
            raise ValidationError("vehicle_id too long (max 100)")

    def _allowed_fields(self) -> set:
        return {
            "certification_valid_until",
            "corrective_actions_completed",
            "corrective_actions_required",
            "cost",
            "critical_defects",
            "defects_found",
            "duration_minutes",
            "follow_up_date",
            "inspection_date",
            "inspection_type",
            "inspector_name",
            "max_score",
            "minor_defects",
            "notes",
            "passed",
            "photos_taken",
            "score",
            "tags",
            "vehicle_id",
        }

    def quality_score_trend(self) -> dict:
        """Analyze quality score trends over time."""
        items = self.list_unbound()
        by_period: dict[str, list[float]] = {}
        for item in items:
            date = item.get("inspection_date", "")
            score = item.get("score")
            max_score = item.get("max_score")
            if date and score is not None and max_score:
                period = date[:7]
                normalized = round(float(score) / float(max_score) * 100, 1)
                if period not in by_period:
                    by_period[period] = []
                by_period[period].append(normalized)
        trend: list[dict] = []
        for period in sorted(by_period.keys()):
            scores = by_period[period]
            trend.append(
                {
                    "period": period,
                    "avg_score": round(sum(scores) / len(scores), 1),
                    "min_score": round(min(scores), 1),
                    "max_score": round(max(scores), 1),
                    "inspections": len(scores),
                }
            )
        improving = False
        if len(trend) >= 2:
            improving = trend[-1]["avg_score"] > trend[-2]["avg_score"]
        return {"trend": trend, "improving": improving}

    def defect_rate_analysis(self) -> dict:
        """Analyze defect rates by vehicle and inspection type."""
        items = self.list_unbound()
        total_defects = 0
        total_critical = 0
        total_minor = 0
        by_vehicle: dict[str, int] = {}
        by_type: dict[str, int] = {}
        for item in items:
            defects = int(item.get("defects_found", 0))
            critical = int(item.get("critical_defects", 0))
            minor = int(item.get("minor_defects", 0))
            total_defects += defects
            total_critical += critical
            total_minor += minor
            vid = item.get("vehicle_id", "")
            by_vehicle[vid] = by_vehicle.get(vid, 0) + defects
            itype = item.get("inspection_type", "unknown")
            by_type[itype] = by_type.get(itype, 0) + defects
        total = len(items)
        avg_defects = round(total_defects / total, 2) if total > 0 else 0.0
        worst_vehicles = sorted(by_vehicle.items(), key=lambda x: x[1], reverse=True)[:5]
        return {
            "total_inspections": total,
            "total_defects": total_defects,
            "critical_defects": total_critical,
            "minor_defects": total_minor,
            "avg_defects_per_inspection": avg_defects,
            "worst_vehicles": [{"vehicle_id": v, "defects": d} for v, d in worst_vehicles],
            "by_inspection_type": by_type,
        }

    def inspector_performance(self) -> dict:
        """Evaluate inspector performance metrics."""
        items = self.list_unbound()
        inspectors: dict[str, dict] = {}
        for item in items:
            name = item.get("inspector_name", "unknown")
            if name not in inspectors:
                inspectors[name] = {
                    "inspections": 0,
                    "total_duration": 0,
                    "defects_found": 0,
                    "scores": [],
                }
            inspectors[name]["inspections"] += 1
            inspectors[name]["total_duration"] += int(item.get("duration_minutes", 0))
            inspectors[name]["defects_found"] += int(item.get("defects_found", 0))
            score = item.get("score")
            max_s = item.get("max_score")
            if score is not None and max_s:
                inspectors[name]["scores"].append(float(score) / float(max_s) * 100)
        result: list[dict] = []
        for name, data in inspectors.items():
            count = data["inspections"]
            scores = data["scores"]
            result.append(
                {
                    "inspector": name,
                    "inspections": count,
                    "avg_duration_min": round(data["total_duration"] / count, 1),
                    "avg_defects_found": round(data["defects_found"] / count, 2),
                    "avg_quality_score": (round(sum(scores) / len(scores), 1) if scores else 0.0),
                }
            )
        result.sort(key=lambda x: x["avg_defects_found"], reverse=True)
        return {"inspectors": result}

    def corrective_action_completion(self) -> dict:
        """Track corrective action completion rates."""
        items = self.list_unbound()
        total_required = 0
        total_completed = 0
        overdue = 0
        now = datetime.utcnow().isoformat()
        for item in items:
            required = int(item.get("corrective_actions_required", 0))
            completed = int(item.get("corrective_actions_completed", 0))
            total_required += required
            total_completed += completed
            follow_up = item.get("follow_up_date", "")
            if required > completed and follow_up and follow_up < now:
                overdue += 1
        return {
            "total_actions_required": total_required,
            "total_completed": total_completed,
            "completion_rate": (round(total_completed / total_required * 100, 1) if total_required > 0 else 0.0),
            "overdue_follow_ups": overdue,
            "open_actions": total_required - total_completed,
        }

    def certify_vehicle(self, qa_id: str, valid_until: str) -> dict:
        """Certify a vehicle after quality inspection."""
        if not valid_until:
            raise ValidationError("Certification valid until date is required")
        with self._guarded_write("certify_vehicle", qa_id) as items:
            item = next((i for i in items if i["id"] == qa_id), None)
            if not item:
                raise NotFoundError(f"QA record {qa_id} not found")
            item["passed"] = True
            item["certification_valid_until"] = valid_until
            item["updated_at"] = current_timestamp()
        self._audit(
            "certify_vehicle",
            qa_id,
            {"valid_until": valid_until},
        )
        return item
