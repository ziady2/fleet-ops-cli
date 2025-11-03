"""Fleet domain module: FleetTelematicsAnalysisManager."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetTelematicsAnalysisManager(BaseManager):
    """Manager for fleet telematics analysis operations."""

    COLLECTION_NAME = "fleet_telematics_analysis"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"analysis_type", "device_id", "period_start", "vehicle_id"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("vehicle_id", "")) > 50:
            raise ValidationError("vehicle_id too long (max 50)")
        if len(data.get("device_id", "")) > 50:
            raise ValidationError("device_id too long (max 50)")
        if len(data.get("analysis_type", "")) > 50:
            raise ValidationError("analysis_type too long (max 50)")
        if len(data.get("period_start", "")) > 30:
            raise ValidationError("period_start too long (max 30)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        return {
            "analysis_type",
            "avg_speed_kmh",
            "data_points_count",
            "device_id",
            "distance_km",
            "fuel_efficiency_lper100km",
            "harsh_braking_count",
            "idle_time_minutes",
            "max_speed_kmh",
            "notes",
            "period_end",
            "period_start",
            "rapid_acceleration_count",
            "tags",
            "vehicle_id",
        }

    def finalize_analysis(self, analysis_id: str, summary: str) -> dict:
        if len(summary) > 2000:
            raise ValidationError("Summary too long (max 2000)")
        with self._guarded_write("finalize_analysis", analysis_id) as items:
            item = next((i for i in items if i["id"] == analysis_id), None)
            if not item:
                raise NotFoundError(f"FleetTelematicsAnalysisManager item {analysis_id} not found")
            item["summary"] = summary
            item["finalized_at"] = current_timestamp()
            item["updated_at"] = current_timestamp()
        self._audit("finalize_analysis", analysis_id, {"summary_length": len(summary)})
        return item

    def get_analyses_by_vehicle(self, vehicle_id: str) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if i.get("vehicle_id") == vehicle_id]

    def get_high_speed_analyses(self, threshold_kmh: float = 120.0) -> list[dict]:
        items = self.list_unbound()
        return [
            i for i in items if isinstance(i.get("max_speed_kmh"), (int, float)) and i["max_speed_kmh"] > threshold_kmh
        ]

    def calculate_fleet_avg_speed(self) -> float:
        items = self.list_unbound()
        speeds = [i["avg_speed_kmh"] for i in items if isinstance(i.get("avg_speed_kmh"), (int, float))]
        if not speeds:
            return 0.0
        return sum(speeds) / len(speeds)

    def get_harsh_driving_reports(self, min_events: int = 5) -> list[dict]:
        items = self.list_unbound()
        return [
            i for i in items if (i.get("harsh_braking_count", 0) + i.get("rapid_acceleration_count", 0)) >= min_events
        ]
