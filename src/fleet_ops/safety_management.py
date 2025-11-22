"""Manager for safety records operations."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError


class SafetyManagementManager(BaseManager):
    """Manage safety records."""

    COLLECTION_NAME = "safety_records"

    def _validate_data(self, data: dict) -> None:
        """Validate input data before creation."""
        required = {"date", "incident_type", "location", "severity"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("incident_type", "")) > 100:
            raise ValidationError("incident_type too long (max 100)")
        if len(data.get("location", "")) > 200:
            raise ValidationError("location too long (max 200)")
        if len(data.get("severity", "")) > 50:
            raise ValidationError("severity too long (max 50)")
        if len(data.get("description", "")) > 500:
            raise ValidationError("description too long (max 500)")
        if len(data.get("corrective_action", "")) > 500:
            raise ValidationError("corrective_action too long (max 500)")
        if len(data.get("report_number", "")) > 100:
            raise ValidationError("report_number too long (max 100)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        """Return fields allowed in update()."""
        return {
            "corrective_action",
            "date",
            "description",
            "driver_id",
            "incident_type",
            "injuries",
            "investigation_status",
            "location",
            "notes",
            "property_damage",
            "report_number",
            "severity",
            "tags",
            "vehicle_id",
        }

    def update_investigation(self, record_id: str, investigation_status: str) -> dict:
        """Update the investigation status."""
        from .utils import current_timestamp

        with self._guarded_write("update_investigation", record_id) as items:
            record = next((r for r in items if r["id"] == record_id), None)
            if not record:
                raise NotFoundError(f"Record {record_id} not found")
            record["investigation_status"] = investigation_status
            record["updated_at"] = current_timestamp()
        self._audit(
            "update_investigation",
            record_id,
            {"investigation_status": investigation_status},
        )
        return record

    def get_by_severity(self, severity: str) -> list[dict]:
        """Get records by severity."""
        items = self.list_unbound()
        return [i for i in items if i.get("severity") == severity]

    def get_by_vehicle(self, vehicle_id: str) -> list[dict]:
        """Get records by vehicle_id."""
        items = self.list_unbound()
        return [i for i in items if i.get("vehicle_id") == vehicle_id]
