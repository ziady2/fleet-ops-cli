"""Driver regulatory compliance management."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class DriverComplianceManager(BaseManager):
    """Driver regulatory compliance tracking and management."""

    COLLECTION_NAME = "driver_compliance"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"driver_id", "regulation_type", "compliance_period"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("driver_id", "")) > 100:
            raise ValidationError("driver_id too long (max 100)")
        if len(data.get("regulation_type", "")) > 200:
            raise ValidationError("regulation_type too long (max 200)")
        if len(data.get("compliance_period", "")) > 50:
            raise ValidationError("compliance_period too long (max 50)")
        if len(data.get("violation_description", "")) > 1000:
            raise ValidationError("violation_description too long (max 1000)")

    def _allowed_fields(self) -> set:
        return {
            "audit_date",
            "certification_expiry",
            "certification_number",
            "compliance_period",
            "compliance_score",
            "corrective_action",
            "driver_id",
            "drug_test_date",
            "drug_test_result",
            "fine_amount",
            "hours_logged",
            "medical_cert_expiry",
            "notes",
            "physical_exam_date",
            "points_on_license",
            "regulation_type",
            "tags",
            "training_completed",
            "violation_count",
            "violation_description",
        }

    def compliance_dashboard(self) -> dict:
        """Generate driver compliance dashboard."""
        items = self.list_unbound()
        total_compliant = 0
        total_violations = 0
        total_fines = 0.0
        by_regulation: dict[str, dict] = {}
        for item in items:
            score = float(item.get("compliance_score", 0))
            violations = int(item.get("violation_count", 0))
            fines = float(item.get("fine_amount", 0))
            reg = item.get("regulation_type", "other")
            if score >= 90:
                total_compliant += 1
            total_violations += violations
            total_fines += fines
            if reg not in by_regulation:
                by_regulation[reg] = {
                    "count": 0,
                    "compliant": 0,
                    "violations": 0,
                    "fines": 0.0,
                }
            by_regulation[reg]["count"] += 1
            if score >= 90:
                by_regulation[reg]["compliant"] += 1
            by_regulation[reg]["violations"] += violations
            by_regulation[reg]["fines"] += fines
        total = len(items)
        reg_summary: list[dict] = []
        for reg, data in by_regulation.items():
            reg_summary.append(
                {
                    "regulation": reg,
                    "records": data["count"],
                    "compliance_rate": (
                        round(
                            data["compliant"] / data["count"] * 100,
                            1,
                        )
                        if data["count"] > 0
                        else 0.0
                    ),
                    "violations": data["violations"],
                    "total_fines": round(data["fines"], 2),
                }
            )
        return {
            "total_records": total,
            "compliance_rate": (round(total_compliant / total * 100, 1) if total > 0 else 0.0),
            "total_violations": total_violations,
            "total_fines": round(total_fines, 2),
            "by_regulation": reg_summary,
        }

    def medical_certification_status(self) -> dict:
        """Check medical certification and physical exam status."""
        items = self.list_unbound()
        valid_medical = 0
        expired_medical = 0
        drivers_with_physicals: list[dict] = []
        for item in items:
            med_expiry = item.get("medical_cert_expiry", "")
            physical = item.get("physical_exam_date", "")
            cert_num = item.get("certification_number", "")
            if med_expiry and cert_num:
                valid_medical += 1
            elif med_expiry:
                expired_medical += 1
            if physical:
                drivers_with_physicals.append(
                    {
                        "driver_id": item.get("driver_id", ""),
                        "physical_exam_date": physical,
                        "medical_cert_expiry": med_expiry,
                        "certification_number": cert_num,
                    }
                )
        return {
            "valid_medical_certs": valid_medical,
            "expired_or_missing": expired_medical,
            "physical_exams_on_file": len(drivers_with_physicals),
            "recent_physicals": drivers_with_physicals[:10],
        }

    def drug_testing_report(self) -> dict:
        """Report on drug and alcohol testing compliance."""
        items = self.list_unbound()
        tested = 0
        not_tested = 0
        by_result: dict[str, int] = {}
        for item in items:
            test_date = item.get("drug_test_date", "")
            result = item.get("drug_test_result", "")
            if test_date:
                tested += 1
                if result:
                    by_result[result] = by_result.get(result, 0) + 1
            else:
                not_tested += 1
        total = len(items)
        return {
            "total_drivers": total,
            "tested": tested,
            "not_tested": not_tested,
            "testing_rate": (round(tested / total * 100, 1) if total > 0 else 0.0),
            "results_distribution": by_result,
        }

    def violation_analysis(self) -> dict:
        """Analyze violation patterns across drivers."""
        items = self.list_unbound()
        by_driver: dict[str, dict] = {}
        total_points = 0
        for item in items:
            did = item.get("driver_id", "")
            violations = int(item.get("violation_count", 0))
            points = int(item.get("points_on_license", 0))
            fines = float(item.get("fine_amount", 0))
            corrective = item.get("corrective_action", "")
            total_points += points
            if did not in by_driver:
                by_driver[did] = {
                    "violations": 0,
                    "points": 0,
                    "fines": 0.0,
                    "corrective_actions": 0,
                }
            by_driver[did]["violations"] += violations
            by_driver[did]["points"] += points
            by_driver[did]["fines"] += fines
            if corrective:
                by_driver[did]["corrective_actions"] += 1
        worst_drivers: list[dict] = []
        for did, data in by_driver.items():
            if data["violations"] > 0:
                worst_drivers.append(
                    {
                        "driver_id": did,
                        "violations": data["violations"],
                        "points": data["points"],
                        "total_fines": round(data["fines"], 2),
                        "corrective_actions": data["corrective_actions"],
                    }
                )
        worst_drivers.sort(key=lambda x: x["violations"], reverse=True)
        return {
            "total_points_across_fleet": total_points,
            "drivers_with_violations": len(worst_drivers),
            "worst_drivers": worst_drivers[:10],
        }

    def record_violation(
        self,
        record_id: str,
        description: str,
        fine: float,
    ) -> dict:
        """Record a compliance violation."""
        if len(description) > 1000:
            raise ValidationError("Violation description too long (max 1000)")
        if fine < 0:
            raise ValidationError("Fine amount cannot be negative")
        with self._guarded_write("record_violation", record_id) as items:
            item = next(
                (i for i in items if i["id"] == record_id),
                None,
            )
            if not item:
                raise NotFoundError(f"Record {record_id} not found")
            current = int(item.get("violation_count", 0))
            item["violation_count"] = current + 1
            item["violation_description"] = description
            item["fine_amount"] = fine
            item["updated_at"] = current_timestamp()
        self._audit(
            "record_violation",
            record_id,
            {"fine": fine},
        )
        return item
