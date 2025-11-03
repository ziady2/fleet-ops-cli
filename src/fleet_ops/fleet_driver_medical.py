"""Fleet driver medical records and certifications."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetDriverMedicalManager(BaseManager):
    """Fleet driver medical certification and health management."""

    COLLECTION_NAME = "fleet_driver_medical"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"driver_id", "exam_type", "examining_physician"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("driver_id", "")) > 100:
            raise ValidationError("driver_id too long (max 100)")
        if len(data.get("exam_type", "")) > 100:
            raise ValidationError("exam_type too long (max 100)")
        if len(data.get("examining_physician", "")) > 200:
            raise ValidationError("examining_physician too long (max 200)")

    def _allowed_fields(self) -> set:
        return {
            "blood_pressure",
            "certification_class",
            "drug_test_result",
            "driver_id",
            "exam_date",
            "exam_result",
            "exam_type",
            "examining_physician",
            "expiry_date",
            "hearing_test_result",
            "medical_conditions",
            "notes",
            "restrictions",
            "tags",
            "vision_test_result",
        }

    def certification_overview(self) -> dict:
        """Overview of driver medical certifications."""
        items = self.list_unbound()
        now = current_timestamp()[:10]
        valid_count = 0
        expired_count = 0
        expiring_soon: list[dict] = []
        by_class: dict[str, int] = {}
        for item in items:
            expiry = item.get("expiry_date", "")
            cert_class = item.get("certification_class", "standard")
            by_class[cert_class] = by_class.get(cert_class, 0) + 1
            if expiry:
                if expiry >= now:
                    valid_count += 1
                    expiring_soon.append(
                        {
                            "driver_id": item.get("driver_id", ""),
                            "expiry_date": expiry,
                            "cert_class": cert_class,
                        }
                    )
                else:
                    expired_count += 1
        expiring_soon.sort(key=lambda x: x["expiry_date"])
        return {
            "total_records": len(items),
            "valid": valid_count,
            "expired": expired_count,
            "by_certification_class": by_class,
            "expiring_soonest": expiring_soon[:10],
        }

    def drug_test_summary(self) -> dict:
        """Summarize drug test results."""
        items = self.list_unbound()
        by_result: dict[str, int] = {}
        total_tests = 0
        for item in items:
            result = item.get("drug_test_result", "")
            if result:
                total_tests += 1
                by_result[result] = by_result.get(result, 0) + 1
        return {"total_tests": total_tests, "by_result": by_result}

    def vision_hearing_report(self) -> dict:
        """Report on vision and hearing test results."""
        items = self.list_unbound()
        vision_pass = 0
        vision_fail = 0
        hearing_pass = 0
        hearing_fail = 0
        for item in items:
            vision = item.get("vision_test_result", "")
            hearing = item.get("hearing_test_result", "")
            if vision == "pass":
                vision_pass += 1
            elif vision == "fail":
                vision_fail += 1
            if hearing == "pass":
                hearing_pass += 1
            elif hearing == "fail":
                hearing_fail += 1
        return {
            "vision_pass": vision_pass,
            "vision_fail": vision_fail,
            "hearing_pass": hearing_pass,
            "hearing_fail": hearing_fail,
        }

    def restriction_analysis(self) -> dict:
        """Analyze medical restrictions on drivers."""
        items = self.list_unbound()
        restricted: list[dict] = []
        conditions: dict[str, int] = {}
        for item in items:
            restriction = item.get("restrictions", "")
            condition = item.get("medical_conditions", "")
            if restriction:
                restricted.append(
                    {
                        "driver_id": item.get("driver_id", ""),
                        "restrictions": restriction,
                        "certification_class": item.get("certification_class", ""),
                    }
                )
            if condition:
                conditions[condition] = conditions.get(condition, 0) + 1
        return {
            "restricted_drivers": len(restricted),
            "restrictions": restricted[:10],
            "medical_conditions": conditions,
        }

    def update_exam_result(self, record_id: str, result: str) -> dict:
        """Update a medical exam result."""
        valid_results = {"pass", "fail", "conditional", "pending"}
        if result not in valid_results:
            raise ValidationError(f"Invalid result. Must be one of: {valid_results}")
        with self._guarded_write("update_exam_result", record_id) as items:
            item = next((i for i in items if i["id"] == record_id), None)
            if not item:
                raise NotFoundError(f"Record {record_id} not found")
            item["exam_result"] = result
            item["updated_at"] = current_timestamp()
        self._audit("update_exam_result", record_id, {"result": result})
        return item
