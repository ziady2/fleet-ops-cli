"""Manager for accident reports operations."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError


class AccidentReportingManager(BaseManager):
    """Manage accident reports."""

    COLLECTION_NAME = "accident_reports"

    def _validate_data(self, data: dict) -> None:
        """Validate input data before creation."""
        required = {"date", "location", "report_number", "vehicle_id"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("report_number", "")) > 100:
            raise ValidationError("report_number too long (max 100)")
        if len(data.get("location", "")) > 200:
            raise ValidationError("location too long (max 200)")
        if len(data.get("description", "")) > 500:
            raise ValidationError("description too long (max 500)")
        if len(data.get("severity", "")) > 50:
            raise ValidationError("severity too long (max 50)")
        if len(data.get("police_report_number", "")) > 100:
            raise ValidationError("police_report_number too long (max 100)")
        if len(data.get("insurance_claim_number", "")) > 100:
            raise ValidationError("insurance_claim_number too long (max 100)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        """Return fields allowed in update()."""
        return {
            "date",
            "description",
            "driver_id",
            "fatalities_count",
            "injuries_count",
            "insurance_claim_number",
            "location",
            "notes",
            "police_report_number",
            "property_damage_estimate",
            "report_number",
            "severity",
            "tags",
            "vehicle_id",
            "witnesses",
        }

    def add_witness(self, report_id: str, witness_info: str) -> dict:
        """Add a witness to an accident report."""
        from .utils import current_timestamp

        with self._guarded_write("add_witness", report_id) as items:
            report = next((r for r in items if r["id"] == report_id), None)
            if not report:
                raise NotFoundError(f"Report {report_id} not found")
            witnesses = report.get("witnesses", [])
            if not isinstance(witnesses, list):
                witnesses = []
            witnesses.append(witness_info)
            report["witnesses"] = witnesses
            report["updated_at"] = current_timestamp()
        self._audit(
            "add_witness",
            report_id,
            {"witness_info": witness_info},
        )
        return report

    def get_by_vehicle(self, vehicle_id: str) -> list[dict]:
        """Get records by vehicle_id."""
        items = self.list_unbound()
        return [i for i in items if i.get("vehicle_id") == vehicle_id]

    def get_by_severity(self, severity: str) -> list[dict]:
        """Get records by severity."""
        items = self.list_unbound()
        return [i for i in items if i.get("severity") == severity]
