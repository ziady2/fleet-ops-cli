"""Manager for inspections operations."""

from .base_manager import BaseManager
from .constants import INSPECTION_RESULTS
from .exceptions import NotFoundError, ValidationError


class VehicleInspectionManager(BaseManager):
    """Manage inspections."""

    COLLECTION_NAME = "inspections"

    def _validate_data(self, data: dict) -> None:
        """Validate input data before creation."""
        required = {
            "inspection_date",
            "inspection_type",
            "inspector",
            "vehicle_id",
        }
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("inspector", "")) > 200:
            raise ValidationError("inspector too long (max 200)")
        if len(data.get("inspection_type", "")) > 100:
            raise ValidationError("inspection_type too long (max 100)")
        if len(data.get("result", "")) > 50:
            raise ValidationError("result too long (max 50)")
        if len(data.get("findings", "")) > 500:
            raise ValidationError("findings too long (max 500)")
        if len(data.get("corrective_actions", "")) > 500:
            raise ValidationError("corrective_actions too long (max 500)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        """Return fields allowed in update()."""
        return {
            "corrective_actions",
            "duration_minutes",
            "findings",
            "inspection_date",
            "inspection_type",
            "inspector",
            "mileage_at_inspection",
            "next_inspection_date",
            "notes",
            "result",
            "tags",
            "vehicle_id",
        }

    def record_result(self, inspection_id: str, result: str) -> dict:
        """Record the result of an inspection."""
        if result not in INSPECTION_RESULTS:
            raise ValidationError(f"Invalid result: {result}. Valid: {INSPECTION_RESULTS}")
        from .utils import current_timestamp

        with self._guarded_write("record_result", inspection_id) as items:
            inspection = next((i for i in items if i["id"] == inspection_id), None)
            if not inspection:
                raise NotFoundError(f"Inspection {inspection_id} not found")
            inspection["result"] = result
            inspection["updated_at"] = current_timestamp()
        self._audit(
            "record_result",
            inspection_id,
            {"result": result},
        )
        return inspection

    def get_by_vehicle(self, vehicle_id: str) -> list[dict]:
        """Get records by vehicle_id."""
        items = self.list_unbound()
        return [i for i in items if i.get("vehicle_id") == vehicle_id]

    def get_failed_inspections(self) -> list[dict]:
        """Get all failed inspections."""
        items = self.list_unbound()
        return [i for i in items if i.get("result") == "fail"]
