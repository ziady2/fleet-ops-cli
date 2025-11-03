"""Fleet domain module: FleetLightingInspectionManager."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetLightingInspectionManager(BaseManager):
    """Manager for fleet lighting inspection operations."""

    COLLECTION_NAME = "fleet_lighting_inspection"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"functional", "light_position", "light_type", "vehicle_id"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("vehicle_id", "")) > 50:
            raise ValidationError("vehicle_id too long (max 50)")
        if len(data.get("light_position", "")) > 50:
            raise ValidationError("light_position too long (max 50)")
        if len(data.get("light_type", "")) > 50:
            raise ValidationError("light_type too long (max 50)")
        if len(data.get("bulb_type", "")) > 50:
            raise ValidationError("bulb_type too long (max 50)")
        if len(data.get("lens_condition", "")) > 50:
            raise ValidationError("lens_condition too long (max 50)")
        if len(data.get("wiring_condition", "")) > 50:
            raise ValidationError("wiring_condition too long (max 50)")
        if len(data.get("inspector_id", "")) > 50:
            raise ValidationError("inspector_id too long (max 50)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        return {
            "brightness_pct",
            "bulb_type",
            "color_temperature",
            "functional",
            "hours_used",
            "inspector_id",
            "last_replaced_date",
            "lens_condition",
            "light_position",
            "light_type",
            "notes",
            "tags",
            "vehicle_id",
            "wiring_condition",
        }

    def report_failure(self, inspection_id: str, failure_reason: str) -> dict:
        if len(failure_reason) > 500:
            raise ValidationError("Failure reason too long (max 500)")
        with self._guarded_write("report_failure", inspection_id) as items:
            item = next((i for i in items if i["id"] == inspection_id), None)
            if not item:
                raise NotFoundError(f"FleetLightingInspectionManager item {inspection_id} not found")
            item["functional"] = False
            item["failure_reason"] = failure_reason
            item["reported_at"] = current_timestamp()
            item["updated_at"] = current_timestamp()
        self._audit("report_failure", inspection_id, {"failure_reason": failure_reason})
        return item

    def get_by_vehicle(self, vehicle_id: str) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if i.get("vehicle_id") == vehicle_id]

    def get_non_functional(self) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if i.get("functional") is False]

    def get_dim_lights(self, threshold_pct: float = 50.0) -> list[dict]:
        items = self.list_unbound()
        return [
            i
            for i in items
            if isinstance(i.get("brightness_pct"), (int, float)) and i["brightness_pct"] < threshold_pct
        ]

    def calculate_failure_rate(self) -> float:
        items = self.list_unbound()
        if not items:
            return 0.0
        failed = sum(1 for i in items if i.get("functional") is False)
        return (failed / len(items)) * 100
