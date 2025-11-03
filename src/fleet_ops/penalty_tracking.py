"""Fleet operations penalty tracking module."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .validators import sanitize_text


class PenaltyTrackingManager(BaseManager):
    """Manager for penalties operations."""

    COLLECTION_NAME = "penalties"

    def _validate_data(self, data: dict) -> None:
        """Validate required fields and string lengths."""
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"driver_id", "fine_amount", "violation_date", "violation_type"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("violation_type", "")) > 200:
            raise ValidationError("violation_type too long (max 200)")
        if len(data.get("location", "")) > 500:
            raise ValidationError("location too long (max 500)")
        if len(data.get("resolution", "")) > 500:
            raise ValidationError("resolution too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        """Fields allowed in update operations."""
        return {
            "contested",
            "court_date",
            "driver_id",
            "fine_amount",
            "location",
            "notes",
            "paid",
            "points",
            "resolution",
            "tags",
            "vehicle_id",
            "violation_date",
            "violation_type",
        }

    def calculate_driver_risk_score(self, driver_id: str) -> dict:
        """Calculate a risk score based on violation history."""
        if len(driver_id) > 100:
            raise ValidationError("driver_id too long (max 100)")
        import datetime

        items = self.list_unbound()
        driver_penalties = [p for p in items if p.get("driver_id") == driver_id]
        now = datetime.datetime.now(datetime.timezone.utc)
        recent_penalties: list[dict] = []
        for p in driver_penalties:
            try:
                vd = datetime.datetime.fromisoformat(p.get("violation_date", "").replace("Z", "+00:00"))
                age_days = (now - vd).days
                if age_days <= 365:
                    p["age_days"] = age_days
                    recent_penalties.append(p)
            except (ValueError, TypeError):
                pass
        severity_weights = {
            "speeding": 3,
            "overweight": 4,
            "logbook_violation": 5,
            "equipment_violation": 2,
            "parking": 1,
            "moving_violation": 3,
            "dui": 10,
            "reckless_driving": 8,
            "expired_documents": 4,
        }
        total_points = 0
        total_fines = 0.0
        for p in recent_penalties:
            vtype = p.get("violation_type", "").lower()
            weight = severity_weights.get(vtype, 2)
            age_factor = max(0.3, 1 - (p.get("age_days", 0) / 365))
            total_points += int(p.get("points", weight)) * age_factor
            total_fines += float(p.get("fine_amount", 0))
        risk_score = min(100, int(total_points * 5))
        risk_level = (
            "critical" if risk_score >= 80 else "high" if risk_score >= 60 else "medium" if risk_score >= 30 else "low"
        )
        return {
            "driver_id": driver_id,
            "risk_score": risk_score,
            "risk_level": risk_level,
            "violations_12m": len(recent_penalties),
            "total_fines_12m": round(total_fines, 2),
            "total_points": round(total_points, 1),
        }

    def detect_habitual_offender(self, threshold_violations: int = 5) -> list[dict]:
        """Identify drivers who exceed a violation threshold in 12 months."""
        import datetime

        items = self.list_unbound()
        now = datetime.datetime.now(datetime.timezone.utc)
        cutoff = now - datetime.timedelta(days=365)
        driver_counts: dict[str, int] = {}
        for p in items:
            try:
                vd = datetime.datetime.fromisoformat(p.get("violation_date", "").replace("Z", "+00:00"))
                if vd >= cutoff:
                    did = p.get("driver_id", "")
                    driver_counts[did] = driver_counts.get(did, 0) + 1
            except (ValueError, TypeError):
                pass
        offenders = []
        for did, count in driver_counts.items():
            if count >= threshold_violations:
                offenders.append({"driver_id": did, "violation_count": count})
        return sorted(offenders, key=lambda x: x["violation_count"], reverse=True)

    def contest_penalty(self, penalty_id: str, reason: str, court_date: str = "") -> dict:
        """Mark a penalty as contested with appeal details."""
        if len(reason) > 500:
            raise ValidationError("reason too long (max 500)")
        if court_date and len(court_date) > 50:
            raise ValidationError("court_date too long (max 50)")
        from .utils import current_timestamp

        with self._guarded_write("contest_penalty", penalty_id) as items:
            penalty = next((p for p in items if p["id"] == penalty_id), None)
            if not penalty:
                raise NotFoundError(f"Penalty {penalty_id} not found")
            if penalty.get("resolution") == "dismissed":
                raise ValidationError("Cannot contest a dismissed penalty")
            penalty["contested"] = True
            penalty["contest_reason"] = reason
            if court_date:
                penalty["court_date"] = court_date
            penalty["resolution"] = "pending_appeal"
            penalty["updated_at"] = current_timestamp()
        self._audit("contest_penalty", penalty_id, {"reason": reason})
        return penalty

    def resolve_penalty(self, penalty_id: str, resolution: str, final_amount: float = -1) -> dict:
        """Resolve a penalty with final outcome."""
        valid_resolutions = ("paid", "dismissed", "reduced", "community_service", "license_action")
        if resolution not in valid_resolutions:
            raise ValidationError(f"Invalid resolution: {resolution}. Valid: {valid_resolutions}")
        from .utils import current_timestamp

        with self._guarded_write("resolve_penalty", penalty_id) as items:
            penalty = next((p for p in items if p["id"] == penalty_id), None)
            if not penalty:
                raise NotFoundError(f"Penalty {penalty_id} not found")
            penalty["resolution"] = resolution
            if final_amount >= 0:
                penalty["final_amount"] = final_amount
            elif resolution == "dismissed":
                penalty["final_amount"] = 0
            else:
                penalty["final_amount"] = float(penalty.get("fine_amount", 0))
            penalty["resolved_at"] = current_timestamp()
            penalty["updated_at"] = current_timestamp()
        self._audit(
            "resolve_penalty",
            penalty_id,
            {
                "resolution": resolution,
                "final_amount": penalty.get("final_amount"),
            },
        )
        return penalty

    def get_fine_summary(self, year: int) -> dict:
        """Get total fines, paid vs outstanding, by violation type for a year."""
        items = self.list_unbound()
        by_type: dict[str, dict[str, float]] = {}
        total_fined = 0.0
        total_paid = 0.0
        for p in items:
            vdate = p.get("violation_date", "")
            if not vdate.startswith(str(year)):
                continue
            vtype = p.get("violation_type", "unknown")
            amount = float(p.get("fine_amount", 0))
            paid_amount = float(p.get("final_amount", amount)) if p.get("resolution") == "paid" else 0
            if vtype not in by_type:
                by_type[vtype] = {"count": 0, "fined": 0.0, "paid": 0.0}
            by_type[vtype]["count"] += 1
            by_type[vtype]["fined"] += amount
            by_type[vtype]["paid"] += paid_amount
            total_fined += amount
            total_paid += paid_amount
        return {
            "year": year,
            "total_fined": round(total_fined, 2),
            "total_paid": round(total_paid, 2),
            "outstanding": round(total_fined - total_paid, 2),
            "by_type": {
                k: {kk: round(vv, 2) if isinstance(vv, float) else vv for kk, vv in v.items()}
                for k, v in by_type.items()
            },
        }
