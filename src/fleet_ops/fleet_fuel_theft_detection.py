"""Fleet domain module: FleetFuelTheftDetectionManager."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetFuelTheftDetectionManager(BaseManager):
    """Manager for fleet fuel theft detection operations."""

    COLLECTION_NAME = "fleet_fuel_theft_detection"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"detected_at_location", "detection_method", "fuel_drop_liters", "vehicle_id"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("vehicle_id", "")) > 50:
            raise ValidationError("vehicle_id too long (max 50)")
        if len(data.get("detection_method", "")) > 100:
            raise ValidationError("detection_method too long (max 100)")
        if len(data.get("detected_at_location", "")) > 300:
            raise ValidationError("detected_at_location too long (max 300)")
        if len(data.get("sensor_id", "")) > 50:
            raise ValidationError("sensor_id too long (max 50)")
        if len(data.get("alert_sent_to", "")) > 100:
            raise ValidationError("alert_sent_to too long (max 100)")
        if len(data.get("investigation_status", "")) > 50:
            raise ValidationError("investigation_status too long (max 50)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        return {
            "actual_level_liters",
            "alert_sent_to",
            "confidence_score",
            "confirmed",
            "detected_at_location",
            "detection_method",
            "estimated_loss_value",
            "expected_level_liters",
            "fuel_drop_liters",
            "investigation_status",
            "notes",
            "sensor_id",
            "tags",
            "vehicle_id",
        }

    def confirm_theft(self, detection_id: str, confirmed: bool, loss_value: float) -> dict:
        if loss_value < 0:
            raise ValidationError("Loss value cannot be negative")
        with self._guarded_write("confirm_theft", detection_id) as items:
            item = next((i for i in items if i["id"] == detection_id), None)
            if not item:
                raise NotFoundError(f"FleetFuelTheftDetectionManager item {detection_id} not found")
            item["confirmed"] = confirmed
            item["estimated_loss_value"] = loss_value
            item["investigation_status"] = "confirmed" if confirmed else "false_alarm"
            item["confirmed_at"] = current_timestamp()
            item["updated_at"] = current_timestamp()
        self._audit("confirm_theft", detection_id, {"confirmed": confirmed, "loss_value": loss_value})
        return item

    def get_detections_by_vehicle(self, vehicle_id: str) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if i.get("vehicle_id") == vehicle_id]

    def get_confirmed_thefts(self) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if i.get("confirmed")]

    def calculate_total_losses(self) -> float:
        items = self.list_unbound()
        return sum(
            i.get("estimated_loss_value", 0)
            for i in items
            if i.get("confirmed") and isinstance(i.get("estimated_loss_value"), (int, float))
        )

    def get_pending_investigations(self) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if i.get("investigation_status") not in {"confirmed", "false_alarm"}]
