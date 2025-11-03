"""Fleet domain module: FleetHornTestingManager."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetHornTestingManager(BaseManager):
    """Manager for fleet horn testing operations."""

    COLLECTION_NAME = "fleet_horn_testing"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"decibel_reading", "horn_type", "test_date", "vehicle_id"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("vehicle_id", "")) > 50:
            raise ValidationError("vehicle_id too long (max 50)")
        if len(data.get("horn_type", "")) > 50:
            raise ValidationError("horn_type too long (max 50)")
        if len(data.get("power_source", "")) > 50:
            raise ValidationError("power_source too long (max 50)")
        if len(data.get("mounting_location", "")) > 100:
            raise ValidationError("mounting_location too long (max 100)")
        if len(data.get("technician_id", "")) > 50:
            raise ValidationError("technician_id too long (max 50)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        return {
            "decibel_reading",
            "duration_seconds",
            "frequency_hz",
            "horn_type",
            "min_decibel_required",
            "mounting_location",
            "next_test_date",
            "notes",
            "passed",
            "power_source",
            "tags",
            "technician_id",
            "test_date",
            "vehicle_id",
        }

    def record_test_result(self, test_id: str, passed: bool) -> dict:
        if not isinstance(passed, bool):
            raise ValidationError("Passed must be a boolean")
        with self._guarded_write("record_test_result", test_id) as items:
            item = next((i for i in items if i["id"] == test_id), None)
            if not item:
                raise NotFoundError(f"FleetHornTestingManager item {test_id} not found")
            item["passed"] = passed
            item["tested_at"] = current_timestamp()
            item["updated_at"] = current_timestamp()
        self._audit("record_test_result", test_id, {"passed": passed})
        return item

    def get_by_vehicle(self, vehicle_id: str) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if i.get("vehicle_id") == vehicle_id]

    def get_failed_tests(self) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if i.get("passed") is False]

    def get_below_minimum(self) -> list[dict]:
        items = self.list_unbound()
        return [
            i
            for i in items
            if isinstance(i.get("decibel_reading"), (int, float))
            and isinstance(i.get("min_decibel_required"), (int, float))
            and i["decibel_reading"] < i["min_decibel_required"]
        ]

    def calculate_avg_decibel(self) -> float:
        items = self.list_unbound()
        vals = [i["decibel_reading"] for i in items if isinstance(i.get("decibel_reading"), (int, float))]
        if not vals:
            return 0.0
        return sum(vals) / len(vals)
