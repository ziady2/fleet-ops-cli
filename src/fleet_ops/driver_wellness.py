"""Domain manager for driver wellness."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class DriverWellnessManager(BaseManager):
    """Manager for driver wellness operations."""

    COLLECTION_NAME = "driver_wellness"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"driver_id", "assessment_type"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(str(data.get("driver_id", ""))) > 50:
            raise ValidationError("driver_id too long (max 50)")
        if len(str(data.get("assessment_type", ""))) > 50:
            raise ValidationError("assessment_type too long (max 50)")
        if len(str(data.get("assessor", ""))) > 100:
            raise ValidationError("assessor too long (max 100)")
        if len(str(data.get("notes", ""))) > 500:
            raise ValidationError("notes too long (max 500)")
        if len(str(data.get("result", ""))) > 50:
            raise ValidationError("result too long (max 50)")

    def _allowed_fields(self) -> set[str]:
        return {"assessor", "notes", "follow_up_date", "driver_id", "result", "assessment_type"}

    def record_fatigue_assessment(self, record_id: str, sleep_hours: float, alertness_score: int) -> dict:
        """Record a driver fatigue assessment with sleep and alertness data."""
        if sleep_hours < 0 or sleep_hours > 24:
            raise ValidationError("sleep_hours must be between 0 and 24")
        if alertness_score < 1 or alertness_score > 10:
            raise ValidationError("alertness_score must be between 1 and 10")
        with self._guarded_write("fatigue_assessment", record_id) as items:
            record = next((r for r in items if r["id"] == record_id), None)
            if not record:
                raise NotFoundError(f"Record {record_id} not found")
            risk_score = 0
            if sleep_hours < 5:
                risk_score += 40
            elif sleep_hours < 7:
                risk_score += 20
            if alertness_score <= 3:
                risk_score += 40
            elif alertness_score <= 5:
                risk_score += 20
            risk_level = "high" if risk_score >= 60 else "medium" if risk_score >= 30 else "low"
            record["sleep_hours"] = sleep_hours
            record["alertness_score"] = alertness_score
            record["fatigue_risk_score"] = risk_score
            record["fatigue_risk_level"] = risk_level
            record["fit_to_drive"] = risk_level != "high"
            record["assessed_at"] = current_timestamp()
            record["updated_at"] = current_timestamp()
        self._audit("fatigue_assessment", record_id, {"risk": risk_level})
        return record

    def record_medical_check(self, record_id: str, blood_pressure: str, vision_ok: bool, hearing_ok: bool) -> dict:
        """Record results of a medical fitness check."""
        if len(blood_pressure) > 20:
            raise ValidationError("blood_pressure too long (max 20)")
        with self._guarded_write("medical_check", record_id) as items:
            record = next((r for r in items if r["id"] == record_id), None)
            if not record:
                raise NotFoundError(f"Record {record_id} not found")
            bp_parts = blood_pressure.split("/")
            bp_concern = False
            if len(bp_parts) == 2:
                try:
                    systolic = int(bp_parts[0])
                    diastolic = int(bp_parts[1])
                    bp_concern = systolic > 140 or diastolic > 90
                except ValueError:
                    bp_concern = True
            record["blood_pressure"] = blood_pressure
            record["bp_concern"] = bp_concern
            record["vision_ok"] = vision_ok
            record["hearing_ok"] = hearing_ok
            record["medically_fit"] = not bp_concern and vision_ok and hearing_ok
            record["medical_check_date"] = current_timestamp()
            record["updated_at"] = current_timestamp()
        self._audit("medical_check", record_id, {"fit": record["medically_fit"]})
        return record

    def get_driver_wellness_score(self, driver_id: str) -> dict:
        """Calculate overall wellness score for a driver (0-100)."""
        if len(driver_id) > 50:
            raise ValidationError("driver_id too long (max 50)")
        records = self.list_unbound()
        driver_records = [r for r in records if r.get("driver_id") == driver_id]
        if not driver_records:
            return {"driver_id": driver_id, "status": "no_data", "score": 0}
        fatigue_records = [r for r in driver_records if r.get("fatigue_risk_score") is not None]
        medical_records = [r for r in driver_records if r.get("medically_fit") is not None]
        fatigue_avg = 0.0
        if fatigue_records:
            avg_risk = sum(r["fatigue_risk_score"] for r in fatigue_records) / len(fatigue_records)
            fatigue_avg = max(0, 100 - avg_risk)
        medical_score = 0.0
        if medical_records:
            fit_count = sum(1 for r in medical_records if r.get("medically_fit"))
            medical_score = fit_count / len(medical_records) * 100
        weights = {"fatigue": 0.5, "medical": 0.5}
        overall = fatigue_avg * weights["fatigue"] + medical_score * weights["medical"]
        return {
            "driver_id": driver_id,
            "overall_score": round(overall, 1),
            "fatigue_score": round(fatigue_avg, 1),
            "medical_score": round(medical_score, 1),
            "assessments": len(driver_records),
            "fit_to_drive": overall >= 60,
        }

    def get_fleet_wellness_report(self) -> dict:
        """Generate fleet-wide wellness statistics."""
        records = self.list_unbound()
        drivers: dict[str, list] = {}
        for r in records:
            did = r.get("driver_id", "")
            drivers.setdefault(did, []).append(r)
        high_risk = 0
        fit_count = 0
        unfit_count = 0
        for did, dr in drivers.items():
            latest = sorted(dr, key=lambda x: x.get("updated_at", ""))[-1]
            if latest.get("fatigue_risk_level") == "high":
                high_risk += 1
            if latest.get("fit_to_drive") is True:
                fit_count += 1
            elif latest.get("fit_to_drive") is False:
                unfit_count += 1
        return {
            "total_drivers": len(drivers),
            "total_assessments": len(records),
            "high_risk_drivers": high_risk,
            "fit_drivers": fit_count,
            "unfit_drivers": unfit_count,
            "fleet_fitness_rate": round(fit_count / max(len(drivers), 1) * 100, 1),
        }
