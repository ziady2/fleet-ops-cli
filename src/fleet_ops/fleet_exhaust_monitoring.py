"""Fleet domain module: FleetExhaustMonitoringManager."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetExhaustMonitoringManager(BaseManager):
    """Manager for fleet exhaust monitoring operations."""

    COLLECTION_NAME = "fleet_exhaust_monitoring"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"co_ppm", "hc_ppm", "test_type", "vehicle_id"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("vehicle_id", "")) > 50:
            raise ValidationError("vehicle_id too long (max 50)")
        if len(data.get("test_type", "")) > 50:
            raise ValidationError("test_type too long (max 50)")
        if len(data.get("dpf_condition", "")) > 50:
            raise ValidationError("dpf_condition too long (max 50)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        return {
            "catalyst_temp_celsius",
            "co_ppm",
            "dpf_condition",
            "egr_functional",
            "hc_ppm",
            "lambda_value",
            "notes",
            "nox_ppm",
            "opacity_pct",
            "scr_functional",
            "tags",
            "test_date",
            "test_type",
            "vehicle_id",
        }

    def record_test(self, monitoring_id: str, opacity_pct: float) -> dict:
        if opacity_pct < 0 or opacity_pct > 100:
            raise ValidationError("Opacity must be 0-100")
        with self._guarded_write("record_test", monitoring_id) as items:
            item = next((i for i in items if i["id"] == monitoring_id), None)
            if not item:
                raise NotFoundError(f"FleetExhaustMonitoringManager item {monitoring_id} not found")
            item["opacity_pct"] = opacity_pct
            item["test_date"] = current_timestamp()
            item["updated_at"] = current_timestamp()
        self._audit("record_test", monitoring_id, {"opacity_pct": opacity_pct})
        return item

    def get_by_vehicle(self, vehicle_id: str) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if i.get("vehicle_id") == vehicle_id]

    def get_high_emission_vehicles(self, co_threshold: float = 500.0) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if isinstance(i.get("co_ppm"), (int, float)) and i["co_ppm"] > co_threshold]

    def get_dpf_issues(self) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if i.get("dpf_condition") in {"clogged", "damaged", "missing"}]

    def calculate_avg_opacity(self) -> float:
        items = self.list_unbound()
        vals = [i["opacity_pct"] for i in items if isinstance(i.get("opacity_pct"), (int, float))]
        if not vals:
            return 0.0
        return sum(vals) / len(vals)
