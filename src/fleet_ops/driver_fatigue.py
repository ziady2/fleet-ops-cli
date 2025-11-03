"""Driver fatigue monitoring and management."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class DriverFatigueManager(BaseManager):
    """Driver fatigue monitoring and management."""

    COLLECTION_NAME = "driver_fatigue"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"driver_id", "monitoring_date", "shift_start_time"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("driver_id", "")) > 100:
            raise ValidationError("driver_id too long (max 100)")
        if len(data.get("monitoring_date", "")) > 50:
            raise ValidationError("monitoring_date too long (max 50)")
        if len(data.get("alert_reason", "")) > 500:
            raise ValidationError("alert_reason too long (max 500)")

    def _allowed_fields(self) -> set:
        return {
            "alert_count",
            "alert_reason",
            "break_taken",
            "break_duration_minutes",
            "consecutive_driving_hours",
            "cumulative_hours_7days",
            "cumulative_hours_14days",
            "driver_id",
            "eye_closure_events",
            "fatigue_score",
            "hard_braking_events",
            "hours_since_last_rest",
            "lane_departure_events",
            "max_continuous_hours",
            "monitoring_date",
            "notes",
            "rest_period_hours",
            "shift_end_time",
            "shift_start_time",
            "speed_variation_index",
            "tags",
            "vehicle_id",
            "yawn_events",
        }

    def fatigue_risk_assessment(self) -> dict:
        """Assess fatigue risk levels across all drivers."""
        items = self.list_unbound()
        risk_levels: dict[str, int] = {
            "critical": 0,
            "high": 0,
            "moderate": 0,
            "low": 0,
        }
        drivers_at_risk: list[dict] = []
        for item in items:
            score = float(item.get("fatigue_score", 0))
            hours = float(item.get("consecutive_driving_hours", 0))
            eye_events = int(item.get("eye_closure_events", 0))
            lane_events = int(item.get("lane_departure_events", 0))
            combined_risk = score * 0.4 + min(hours / 11, 1) * 30 + eye_events * 5 + lane_events * 3
            if combined_risk > 80:
                level = "critical"
            elif combined_risk > 60:
                level = "high"
            elif combined_risk > 40:
                level = "moderate"
            else:
                level = "low"
            risk_levels[level] += 1
            if level in ("critical", "high"):
                drivers_at_risk.append(
                    {
                        "driver_id": item.get("driver_id", ""),
                        "fatigue_score": score,
                        "continuous_hours": hours,
                        "risk_level": level,
                        "combined_risk": round(combined_risk, 1),
                        "eye_closure_events": eye_events,
                        "lane_departures": lane_events,
                    }
                )
        drivers_at_risk.sort(key=lambda x: x["combined_risk"], reverse=True)
        return {
            "total_monitored": len(items),
            "risk_distribution": risk_levels,
            "drivers_at_risk": drivers_at_risk[:10],
            "critical_count": risk_levels["critical"],
        }

    def hours_of_service_compliance(self) -> dict:
        """Check HOS compliance across all monitored drivers."""
        items = self.list_unbound()
        daily_limit = 11.0
        weekly_limit_60 = 60.0
        weekly_limit_70 = 70.0
        violations: list[dict] = []
        compliant = 0
        non_compliant = 0
        for item in items:
            continuous = float(item.get("consecutive_driving_hours", 0))
            weekly_7 = float(item.get("cumulative_hours_7days", 0))
            weekly_14 = float(item.get("cumulative_hours_14days", 0))
            rest = float(item.get("rest_period_hours", 0))
            has_violation = False
            violation_types: list[str] = []
            if continuous > daily_limit:
                has_violation = True
                violation_types.append("daily_limit")
            if weekly_7 > weekly_limit_60:
                has_violation = True
                violation_types.append("60_hour_rule")
            if weekly_14 > weekly_limit_70:
                has_violation = True
                violation_types.append("70_hour_rule")
            if continuous > 8 and rest < 0.5:
                has_violation = True
                violation_types.append("break_requirement")
            if has_violation:
                non_compliant += 1
                violations.append(
                    {
                        "driver_id": item.get("driver_id", ""),
                        "continuous_hours": continuous,
                        "weekly_7day_hours": weekly_7,
                        "weekly_14day_hours": weekly_14,
                        "rest_hours": rest,
                        "violation_types": violation_types,
                    }
                )
            else:
                compliant += 1
        total = len(items)
        return {
            "total_records": total,
            "compliant": compliant,
            "non_compliant": non_compliant,
            "compliance_rate": (round(compliant / total * 100, 1) if total > 0 else 0.0),
            "violations": violations[:10],
        }

    def behavioral_analysis(self) -> dict:
        """Analyze driver behavior patterns related to fatigue."""
        items = self.list_unbound()
        total_braking = 0
        total_lane = 0
        total_eye = 0
        total_yawn = 0
        by_driver: dict[str, dict] = {}
        for item in items:
            did = item.get("driver_id", "")
            braking = int(item.get("hard_braking_events", 0))
            lane = int(item.get("lane_departure_events", 0))
            eye = int(item.get("eye_closure_events", 0))
            yawn = int(item.get("yawn_events", 0))
            speed_var = float(item.get("speed_variation_index", 0))
            total_braking += braking
            total_lane += lane
            total_eye += eye
            total_yawn += yawn
            if did not in by_driver:
                by_driver[did] = {
                    "events": 0,
                    "records": 0,
                    "speed_vars": [],
                }
            by_driver[did]["events"] += braking + lane + eye + yawn
            by_driver[did]["records"] += 1
            if speed_var > 0:
                by_driver[did]["speed_vars"].append(speed_var)
        driver_scores: list[dict] = []
        for did, data in by_driver.items():
            avg_events = round(data["events"] / data["records"], 2)
            avg_speed_var = (
                round(
                    sum(data["speed_vars"]) / len(data["speed_vars"]),
                    3,
                )
                if data["speed_vars"]
                else 0.0
            )
            driver_scores.append(
                {
                    "driver_id": did,
                    "avg_events_per_shift": avg_events,
                    "avg_speed_variation": avg_speed_var,
                    "total_records": data["records"],
                }
            )
        driver_scores.sort(
            key=lambda x: x["avg_events_per_shift"],
            reverse=True,
        )
        total = len(items)
        return {
            "total_records": total,
            "total_hard_braking": total_braking,
            "total_lane_departures": total_lane,
            "total_eye_closures": total_eye,
            "total_yawn_events": total_yawn,
            "driver_rankings": driver_scores[:10],
        }

    def break_compliance(self) -> dict:
        """Analyze break compliance across all shifts."""
        items = self.list_unbound()
        took_break = 0
        no_break = 0
        total_break_time = 0
        needed_break = 0
        for item in items:
            hours = float(item.get("consecutive_driving_hours", 0))
            took = item.get("break_taken", False)
            duration = int(item.get("break_duration_minutes", 0))
            if hours >= 8:
                needed_break += 1
                if took:
                    took_break += 1
                    total_break_time += duration
                else:
                    no_break += 1
        avg_break = round(total_break_time / took_break, 1) if took_break > 0 else 0.0
        return {
            "total_long_shifts": needed_break,
            "breaks_taken": took_break,
            "breaks_missed": no_break,
            "break_compliance_rate": (round(took_break / needed_break * 100, 1) if needed_break > 0 else 0.0),
            "avg_break_duration_min": avg_break,
            "minimum_recommended_min": 30,
        }

    def record_alert(self, record_id: str, reason: str) -> dict:
        """Record a fatigue alert for a driver."""
        if not reason or len(reason) > 500:
            raise ValidationError("Alert reason required (max 500 chars)")
        with self._guarded_write("record_alert", record_id) as items:
            item = next(
                (i for i in items if i["id"] == record_id),
                None,
            )
            if not item:
                raise NotFoundError(f"Fatigue record {record_id} not found")
            current_count = int(item.get("alert_count", 0))
            item["alert_count"] = current_count + 1
            item["alert_reason"] = reason
            item["updated_at"] = current_timestamp()
        self._audit(
            "record_alert",
            record_id,
            {"reason": reason},
        )
        return item
