"""Fleet domain module: FleetSeatInspectionManager."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetSeatInspectionManager(BaseManager):
    """Manager for fleet seat inspection operations."""

    COLLECTION_NAME = "fleet_seat_inspection"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"condition", "seat_position", "seat_type", "vehicle_id"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("vehicle_id", "")) > 50:
            raise ValidationError("vehicle_id too long (max 50)")
        if len(data.get("seat_position", "")) > 30:
            raise ValidationError("seat_position too long (max 30)")
        if len(data.get("seat_type", "")) > 50:
            raise ValidationError("seat_type too long (max 50)")
        if len(data.get("condition", "")) > 50:
            raise ValidationError("condition too long (max 50)")
        if len(data.get("upholstery_material", "")) > 50:
            raise ValidationError("upholstery_material too long (max 50)")
        if len(data.get("suspension_type", "")) > 50:
            raise ValidationError("suspension_type too long (max 50)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        return {
            "adjustable",
            "condition",
            "headrest_condition",
            "heating_functional",
            "last_cleaned_date",
            "lumbar_support",
            "notes",
            "seat_position",
            "seat_type",
            "seatbelt_condition",
            "suspension_type",
            "tags",
            "upholstery_material",
            "vehicle_id",
        }

    def report_issue(self, inspection_id: str, issue_description: str) -> dict:
        if len(issue_description) > 500:
            raise ValidationError("Issue description too long (max 500)")
        with self._guarded_write("report_issue", inspection_id) as items:
            item = next((i for i in items if i["id"] == inspection_id), None)
            if not item:
                raise NotFoundError(f"FleetSeatInspectionManager item {inspection_id} not found")
            item["condition"] = "needs_repair"
            item["issue_description"] = issue_description
            item["issue_reported_at"] = current_timestamp()
            item["updated_at"] = current_timestamp()
        self._audit("report_issue", inspection_id, {"issue_description": issue_description})
        return item

    def get_by_vehicle(self, vehicle_id: str) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if i.get("vehicle_id") == vehicle_id]

    def get_seats_needing_repair(self) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if i.get("condition") in {"needs_repair", "damaged", "worn"}]

    def get_seatbelt_issues(self) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if i.get("seatbelt_condition") in {"worn", "damaged", "missing"}]

    def calculate_repair_rate(self) -> float:
        items = self.list_unbound()
        if not items:
            return 0.0
        needing = sum(1 for i in items if i.get("condition") in {"needs_repair", "damaged", "worn"})
        return (needing / len(items)) * 100
