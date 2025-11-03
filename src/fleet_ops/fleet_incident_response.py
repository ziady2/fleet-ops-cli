"""Fleet domain module: FleetIncidentResponseManager."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetIncidentResponseManager(BaseManager):
    """Manager for fleet incident response operations."""

    COLLECTION_NAME = "fleet_incident_response"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"incident_type", "location", "reported_by", "severity"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("incident_type", "")) > 100:
            raise ValidationError("incident_type too long (max 100)")
        if len(data.get("severity", "")) > 20:
            raise ValidationError("severity too long (max 20)")
        if len(data.get("reported_by", "")) > 100:
            raise ValidationError("reported_by too long (max 100)")
        if len(data.get("location", "")) > 200:
            raise ValidationError("location too long (max 200)")
        if len(data.get("vehicle_id", "")) > 50:
            raise ValidationError("vehicle_id too long (max 50)")
        if len(data.get("driver_id", "")) > 50:
            raise ValidationError("driver_id too long (max 50)")
        if len(data.get("description", "")) > 2000:
            raise ValidationError("description too long (max 2000)")
        if len(data.get("root_cause", "")) > 1000:
            raise ValidationError("root_cause too long (max 1000)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        return {
            "corrective_actions",
            "cost_estimate",
            "description",
            "driver_id",
            "incident_type",
            "location",
            "notes",
            "reported_by",
            "resolution_time_minutes",
            "response_team",
            "response_time_minutes",
            "root_cause",
            "severity",
            "tags",
            "vehicle_id",
        }

    def resolve_incident(self, incident_id: str, root_cause: str, corrective_actions: str) -> dict:
        if len(root_cause) > 1000:
            raise ValidationError("Root cause too long (max 1000)")
        if len(corrective_actions) > 2000:
            raise ValidationError("Corrective actions too long (max 2000)")
        with self._guarded_write("resolve_incident", incident_id) as items:
            item = next((i for i in items if i["id"] == incident_id), None)
            if not item:
                raise NotFoundError(f"FleetIncidentResponseManager item {incident_id} not found")
            item["root_cause"] = root_cause
            item["corrective_actions"] = corrective_actions
            item["resolved_at"] = current_timestamp()
            item["updated_at"] = current_timestamp()
        self._audit("resolve_incident", incident_id, {"root_cause_length": len(root_cause)})
        return item

    def get_incidents_by_severity(self, severity: str) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if i.get("severity") == severity]

    def get_unresolved_incidents(self) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if not i.get("resolved_at")]

    def calculate_avg_response_time(self) -> float:
        items = self.list_unbound()
        times = [i["response_time_minutes"] for i in items if isinstance(i.get("response_time_minutes"), (int, float))]
        if not times:
            return 0.0
        return sum(times) / len(times)

    def get_incidents_by_vehicle(self, vehicle_id: str) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if i.get("vehicle_id") == vehicle_id]
