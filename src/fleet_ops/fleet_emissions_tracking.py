"""Fleet domain module: FleetEmissionsTrackingManager."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetEmissionsTrackingManager(BaseManager):
    """Manager for fleet emissions tracking operations."""

    COLLECTION_NAME = "fleet_emissions_tracking"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"emission_standard", "fuel_consumed_liters", "period", "vehicle_id"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("vehicle_id", "")) > 50:
            raise ValidationError("vehicle_id too long (max 50)")
        if len(data.get("period", "")) > 30:
            raise ValidationError("period too long (max 30)")
        if len(data.get("emission_standard", "")) > 50:
            raise ValidationError("emission_standard too long (max 50)")
        if len(data.get("fuel_type", "")) > 30:
            raise ValidationError("fuel_type too long (max 30)")
        if len(data.get("certificate_number", "")) > 50:
            raise ValidationError("certificate_number too long (max 50)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        return {
            "certificate_number",
            "co2_kg",
            "distance_km",
            "emission_factor",
            "emission_standard",
            "fuel_consumed_liters",
            "fuel_type",
            "notes",
            "nox_grams",
            "period",
            "pm_grams",
            "tags",
            "test_result",
            "vehicle_id",
        }

    def record_test_result(self, record_id: str, test_result: str, certificate_number: str) -> dict:
        valid_results = {"pass", "fail", "conditional"}
        if test_result not in valid_results:
            raise ValidationError(f"Invalid test result: {test_result}")
        if len(certificate_number) > 50:
            raise ValidationError("Certificate number too long (max 50)")
        with self._guarded_write("record_test_result", record_id) as items:
            item = next((i for i in items if i["id"] == record_id), None)
            if not item:
                raise NotFoundError(f"FleetEmissionsTrackingManager item {record_id} not found")
            item["test_result"] = test_result
            item["certificate_number"] = certificate_number
            item["tested_at"] = current_timestamp()
            item["updated_at"] = current_timestamp()
        self._audit(
            "record_test_result", record_id, {"test_result": test_result, "certificate_number": certificate_number}
        )
        return item

    def get_records_by_vehicle(self, vehicle_id: str) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if i.get("vehicle_id") == vehicle_id]

    def calculate_total_co2(self) -> float:
        items = self.list_unbound()
        return sum(i.get("co2_kg", 0) for i in items if isinstance(i.get("co2_kg"), (int, float)))

    def get_failed_tests(self) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if i.get("test_result") == "fail"]

    def calculate_emission_intensity(self) -> float:
        items = self.list_unbound()
        total_co2 = sum(i.get("co2_kg", 0) for i in items if isinstance(i.get("co2_kg"), (int, float)))
        total_km = sum(i.get("distance_km", 0) for i in items if isinstance(i.get("distance_km"), (int, float)))
        if total_km == 0:
            return 0.0
        return total_co2 / total_km
