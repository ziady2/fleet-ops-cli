"""Fleet roadside assistance management."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetRoadsideAssistanceManager(BaseManager):
    """Fleet roadside assistance and breakdown management."""

    COLLECTION_NAME = "fleet_roadside_assistance"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"call_id", "vehicle_id", "breakdown_type"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("call_id", "")) > 100:
            raise ValidationError("call_id too long (max 100)")
        if len(data.get("vehicle_id", "")) > 100:
            raise ValidationError("vehicle_id too long (max 100)")
        if len(data.get("breakdown_type", "")) > 100:
            raise ValidationError("breakdown_type too long (max 100)")

    def _allowed_fields(self) -> set:
        return {
            "breakdown_type",
            "call_id",
            "cost",
            "driver_id",
            "eta_min",
            "location",
            "notes",
            "provider",
            "resolution",
            "resolution_time_min",
            "response_time_min",
            "service_type",
            "tags",
            "tow_required",
            "vehicle_id",
        }

    def assistance_overview(self) -> dict:
        """Overview of roadside assistance calls."""
        items = self.list_unbound()
        by_type: dict[str, int] = {}
        total_cost = 0.0
        tow_count = 0
        for item in items:
            btype = item.get("breakdown_type", "other")
            cost = float(item.get("cost", 0))
            tow = item.get("tow_required", False)
            by_type[btype] = by_type.get(btype, 0) + 1
            total_cost += cost
            if tow:
                tow_count += 1
        return {
            "total_calls": len(items),
            "total_cost": round(total_cost, 2),
            "tow_required_count": tow_count,
            "by_breakdown_type": by_type,
        }

    def response_time_analysis(self) -> dict:
        """Analyze response times for assistance calls."""
        items = self.list_unbound()
        response_times: list[float] = []
        by_provider: dict[str, list[float]] = {}
        for item in items:
            rt = float(item.get("response_time_min", 0))
            provider = item.get("provider", "unknown")
            if rt > 0:
                response_times.append(rt)
                if provider not in by_provider:
                    by_provider[provider] = []
                by_provider[provider].append(rt)
        provider_avg: list[dict] = []
        for provider, times in by_provider.items():
            provider_avg.append(
                {
                    "provider": provider,
                    "avg_response_min": round(sum(times) / len(times), 1),
                    "calls": len(times),
                }
            )
        provider_avg.sort(key=lambda x: x["avg_response_min"])
        return {
            "avg_response_min": (round(sum(response_times) / len(response_times), 1) if response_times else 0.0),
            "by_provider": provider_avg,
        }

    def cost_analysis(self) -> dict:
        """Analyze roadside assistance costs."""
        items = self.list_unbound()
        by_type: dict[str, dict] = {}
        for item in items:
            btype = item.get("breakdown_type", "other")
            cost = float(item.get("cost", 0))
            if btype not in by_type:
                by_type[btype] = {"count": 0, "total_cost": 0.0}
            by_type[btype]["count"] += 1
            by_type[btype]["total_cost"] += cost
        result: list[dict] = []
        for btype, data in by_type.items():
            avg = round(data["total_cost"] / data["count"], 2) if data["count"] > 0 else 0.0
            result.append(
                {
                    "breakdown_type": btype,
                    "calls": data["count"],
                    "total_cost": round(data["total_cost"], 2),
                    "avg_cost": avg,
                }
            )
        result.sort(key=lambda x: x["total_cost"], reverse=True)
        return {"cost_by_type": result}

    def vehicle_reliability(self) -> dict:
        """Track vehicle reliability based on breakdown frequency."""
        items = self.list_unbound()
        by_vehicle: dict[str, int] = {}
        for item in items:
            vid = item.get("vehicle_id", "unknown")
            by_vehicle[vid] = by_vehicle.get(vid, 0) + 1
        result: list[dict] = []
        for vid, count in by_vehicle.items():
            result.append({"vehicle_id": vid, "breakdowns": count})
        result.sort(key=lambda x: x["breakdowns"], reverse=True)
        return {"least_reliable": result[:10]}

    def resolve_call(self, call_id: str, resolution: str, cost: float) -> dict:
        """Resolve a roadside assistance call."""
        if len(resolution) > 500:
            raise ValidationError("Resolution too long (max 500)")
        if cost < 0:
            raise ValidationError("Cost cannot be negative")
        with self._guarded_write("resolve_call", call_id) as items:
            item = next((i for i in items if i["id"] == call_id), None)
            if not item:
                raise NotFoundError(f"Call {call_id} not found")
            item["resolution"] = resolution
            item["cost"] = cost
            item["updated_at"] = current_timestamp()
        self._audit("resolve_call", call_id, {"cost": cost})
        return item
