"""Domain manager for roadside assistance."""

import math

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class RoadsideAssistanceManager(BaseManager):
    """Manager for roadside assistance operations."""

    COLLECTION_NAME = "roadside_assistance"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"location_lon", "location_lat", "incident_type", "vehicle_id", "driver_id"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(str(data.get("vehicle_id", ""))) > 50:
            raise ValidationError("vehicle_id too long (max 50)")
        if len(str(data.get("driver_id", ""))) > 50:
            raise ValidationError("driver_id too long (max 50)")
        if len(str(data.get("incident_type", ""))) > 50:
            raise ValidationError("incident_type too long (max 50)")
        if len(str(data.get("description", ""))) > 1000:
            raise ValidationError("description too long (max 1000)")
        if len(str(data.get("priority", ""))) > 20:
            raise ValidationError("priority too long (max 20)")
        if len(str(data.get("contact_phone", ""))) > 30:
            raise ValidationError("contact_phone too long (max 30)")
        if len(str(data.get("notes", ""))) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        return {
            "location_lon",
            "description",
            "priority",
            "contact_phone",
            "incident_type",
            "notes",
            "driver_id",
            "location_lat",
            "vehicle_id",
        }

    def dispatch_service(self, request_id: str, provider_id: str, provider_lat: float, provider_lon: float) -> dict:
        """Dispatch a service provider, calculating ETA from distance."""
        if len(provider_id) > 50:
            raise ValidationError("provider_id too long (max 50)")
        with self._guarded_write("dispatch_service", request_id) as items:
            req = next((r for r in items if r["id"] == request_id), None)
            if not req:
                raise NotFoundError(f"Request {request_id} not found")
            if req.get("dispatched"):
                raise ValidationError("Service already dispatched")
            lat1 = math.radians(req.get("location_lat", 0))
            lon1 = math.radians(req.get("location_lon", 0))
            lat2 = math.radians(provider_lat)
            lon2 = math.radians(provider_lon)
            dlat = lat2 - lat1
            dlon = lon2 - lon1
            a = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
            c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
            distance_km = 6371.0 * c
            speed_kmh = 60.0
            eta_minutes = round(distance_km / speed_kmh * 60, 0)
            req["dispatched"] = True
            req["provider_id"] = provider_id
            req["distance_km"] = round(distance_km, 2)
            req["eta_minutes"] = eta_minutes
            req["dispatched_at"] = current_timestamp()
            req["updated_at"] = current_timestamp()
        self._audit("dispatch_service", request_id, {"provider": provider_id, "eta": eta_minutes})
        return req

    def complete_service(self, request_id: str, resolution: str, cost: float) -> dict:
        """Mark a service request as completed with resolution details."""
        if len(resolution) > 500:
            raise ValidationError("resolution too long (max 500)")
        if cost < 0:
            raise ValidationError("Cost cannot be negative")
        with self._guarded_write("complete_service", request_id) as items:
            req = next((r for r in items if r["id"] == request_id), None)
            if not req:
                raise NotFoundError(f"Request {request_id} not found")
            if not req.get("dispatched"):
                raise ValidationError("Cannot complete undispatched request")
            if req.get("completed"):
                raise ValidationError("Service already completed")
            req["completed"] = True
            req["resolution"] = resolution
            req["service_cost"] = round(cost, 2)
            req["completed_at"] = current_timestamp()
            req["updated_at"] = current_timestamp()
        self._audit("complete_service", request_id, {"cost": cost})
        return req

    def get_response_time_stats(self) -> dict:
        """Calculate average response times by incident type."""
        requests = self.list_unbound()
        completed = [r for r in requests if r.get("completed")]
        by_type: dict[str, list[float]] = {}
        for req in completed:
            itype = req.get("incident_type", "unknown")
            eta = req.get("eta_minutes", 0)
            if eta > 0:
                by_type.setdefault(itype, []).append(eta)
        stats = {}
        for itype, etas in by_type.items():
            stats[itype] = {
                "count": len(etas),
                "avg_eta": round(sum(etas) / len(etas), 1),
                "min_eta": round(min(etas), 1),
                "max_eta": round(max(etas), 1),
            }
        total_cost = sum(r.get("service_cost", 0) for r in completed)
        return {
            "total_requests": len(requests),
            "completed": len(completed),
            "pending": len(requests) - len(completed),
            "total_cost": round(total_cost, 2),
            "by_incident_type": stats,
        }

    def escalate_request(self, request_id: str, reason: str) -> dict:
        """Escalate a service request to a higher priority level."""
        if len(reason) > 500:
            raise ValidationError("reason too long (max 500)")
        priority_order = ["low", "medium", "high", "critical"]
        with self._guarded_write("escalate", request_id) as items:
            req = next((r for r in items if r["id"] == request_id), None)
            if not req:
                raise NotFoundError(f"Request {request_id} not found")
            current = req.get("priority", "medium")
            idx = priority_order.index(current) if current in priority_order else 1
            if idx >= len(priority_order) - 1:
                raise ValidationError("Already at highest priority")
            new_priority = priority_order[idx + 1]
            req["priority"] = new_priority
            req["escalation_reason"] = reason
            req["escalated_at"] = current_timestamp()
            escalations = req.get("escalation_count", 0)
            req["escalation_count"] = escalations + 1
            req["updated_at"] = current_timestamp()
        self._audit("escalate", request_id, {"from": current, "to": new_priority})
        return req
