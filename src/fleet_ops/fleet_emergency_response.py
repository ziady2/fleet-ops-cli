"""Fleet emergency response planning."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetEmergencyResponseManager(BaseManager):
    """Fleet emergency response planning and coordination."""

    COLLECTION_NAME = "fleet_emergency_response"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"plan_name", "emergency_type", "region"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("plan_name", "")) > 300:
            raise ValidationError("plan_name too long (max 300)")
        if len(data.get("emergency_type", "")) > 100:
            raise ValidationError("emergency_type too long (max 100)")
        if len(data.get("region", "")) > 200:
            raise ValidationError("region too long (max 200)")

    def _allowed_fields(self) -> set:
        return {
            "activation_count",
            "avg_response_min",
            "contact_list",
            "emergency_type",
            "evacuation_routes",
            "last_drill_date",
            "last_activation_date",
            "notes",
            "plan_name",
            "region",
            "resources_allocated",
            "severity_level",
            "tags",
            "vehicles_designated",
        }

    def readiness_overview(self) -> dict:
        """Overview of emergency response readiness."""
        items = self.list_unbound()
        by_type: dict[str, int] = {}
        by_region: dict[str, int] = {}
        total_vehicles = 0
        for item in items:
            etype = item.get("emergency_type", "general")
            region = item.get("region", "unknown")
            vehicles = int(item.get("vehicles_designated", 0))
            by_type[etype] = by_type.get(etype, 0) + 1
            by_region[region] = by_region.get(region, 0) + 1
            total_vehicles += vehicles
        return {
            "total_plans": len(items),
            "total_designated_vehicles": total_vehicles,
            "by_emergency_type": by_type,
            "by_region": by_region,
        }

    def response_time_analysis(self) -> dict:
        """Analyze emergency response times."""
        items = self.list_unbound()
        response_times: list[float] = []
        by_type: dict[str, list[float]] = {}
        for item in items:
            rt = float(item.get("avg_response_min", 0))
            etype = item.get("emergency_type", "general")
            if rt > 0:
                response_times.append(rt)
                if etype not in by_type:
                    by_type[etype] = []
                by_type[etype].append(rt)
        type_avg: dict[str, float] = {}
        for etype, times in by_type.items():
            type_avg[etype] = round(sum(times) / len(times), 1)
        return {
            "avg_response_min": (round(sum(response_times) / len(response_times), 1) if response_times else 0.0),
            "by_type": type_avg,
        }

    def drill_compliance(self) -> dict:
        """Check drill compliance status."""
        items = self.list_unbound()
        drilled = 0
        not_drilled = 0
        drill_dates: list[dict] = []
        for item in items:
            last_drill = item.get("last_drill_date", "")
            if last_drill:
                drilled += 1
                drill_dates.append(
                    {
                        "plan_name": item.get("plan_name", ""),
                        "last_drill": last_drill,
                        "region": item.get("region", ""),
                    }
                )
            else:
                not_drilled += 1
        drill_dates.sort(key=lambda x: x["last_drill"])
        return {
            "drilled": drilled,
            "not_drilled": not_drilled,
            "oldest_drills": drill_dates[:10],
        }

    def activation_history(self) -> dict:
        """Review emergency activation history."""
        items = self.list_unbound()
        total_activations = 0
        by_type: dict[str, int] = {}
        recent: list[dict] = []
        for item in items:
            count = int(item.get("activation_count", 0))
            etype = item.get("emergency_type", "general")
            total_activations += count
            by_type[etype] = by_type.get(etype, 0) + count
            last_act = item.get("last_activation_date", "")
            if last_act:
                recent.append(
                    {
                        "plan_name": item.get("plan_name", ""),
                        "last_activation": last_act,
                        "activations": count,
                    }
                )
        recent.sort(key=lambda x: x["last_activation"], reverse=True)
        return {
            "total_activations": total_activations,
            "by_type": by_type,
            "recent_activations": recent[:10],
        }

    def activate_plan(self, plan_id: str) -> dict:
        """Activate an emergency response plan."""
        with self._guarded_write("activate_plan", plan_id) as items:
            item = next((i for i in items if i["id"] == plan_id), None)
            if not item:
                raise NotFoundError(f"Plan {plan_id} not found")
            current_count = int(item.get("activation_count", 0))
            item["activation_count"] = current_count + 1
            item["last_activation_date"] = current_timestamp()[:10]
            item["updated_at"] = current_timestamp()
        self._audit("activate_plan", plan_id, {})
        return item
