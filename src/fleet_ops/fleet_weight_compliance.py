"""Fleet domain module: FleetWeightComplianceManager."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetWeightComplianceManager(BaseManager):
    """Manager for fleet weight compliance operations."""

    COLLECTION_NAME = "fleet_weight_compliance"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"axle_count", "gross_weight_kg", "vehicle_id", "weigh_station"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("vehicle_id", "")) > 50:
            raise ValidationError("vehicle_id too long (max 50)")
        if len(data.get("weigh_station", "")) > 200:
            raise ValidationError("weigh_station too long (max 200)")
        if len(data.get("citation_number", "")) > 50:
            raise ValidationError("citation_number too long (max 50)")
        if len(data.get("inspector_name", "")) > 100:
            raise ValidationError("inspector_name too long (max 100)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        return {
            "axle_count",
            "citation_number",
            "gross_weight_kg",
            "inspector_name",
            "max_allowed_weight_kg",
            "notes",
            "overweight_kg",
            "passed",
            "payload_weight_kg",
            "tags",
            "tare_weight_kg",
            "vehicle_id",
            "weigh_date",
            "weigh_station",
        }

    def record_citation(self, record_id: str, citation_number: str, overweight_kg: float) -> dict:
        if len(citation_number) > 50:
            raise ValidationError("Citation number too long (max 50)")
        if overweight_kg <= 0:
            raise ValidationError("Overweight must be positive")
        with self._guarded_write("record_citation", record_id) as items:
            item = next((i for i in items if i["id"] == record_id), None)
            if not item:
                raise NotFoundError(f"FleetWeightComplianceManager item {record_id} not found")
            item["citation_number"] = citation_number
            item["overweight_kg"] = overweight_kg
            item["passed"] = False
            item["citation_date"] = current_timestamp()
            item["updated_at"] = current_timestamp()
        self._audit("record_citation", record_id, {"citation_number": citation_number, "overweight_kg": overweight_kg})
        return item

    def get_failed_inspections(self) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if i.get("passed") is False]

    def get_records_by_vehicle(self, vehicle_id: str) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if i.get("vehicle_id") == vehicle_id]

    def calculate_avg_payload(self) -> float:
        items = self.list_unbound()
        weights = [i["payload_weight_kg"] for i in items if isinstance(i.get("payload_weight_kg"), (int, float))]
        if not weights:
            return 0.0
        return sum(weights) / len(weights)

    def get_overweight_records(self) -> list[dict]:
        items = self.list_unbound()
        return [
            i
            for i in items
            if isinstance(i.get("gross_weight_kg"), (int, float))
            and isinstance(i.get("max_allowed_weight_kg"), (int, float))
            and i["gross_weight_kg"] > i["max_allowed_weight_kg"]
        ]
