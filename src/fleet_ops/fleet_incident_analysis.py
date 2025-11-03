"""Fleet incident analysis and investigation."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetIncidentAnalysisManager(BaseManager):
    """Fleet incident analysis and root cause investigation."""

    COLLECTION_NAME = "fleet_incident_analysis"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"incident_id", "incident_type", "location"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("incident_id", "")) > 100:
            raise ValidationError("incident_id too long (max 100)")
        if len(data.get("incident_type", "")) > 100:
            raise ValidationError("incident_type too long (max 100)")
        if len(data.get("location", "")) > 300:
            raise ValidationError("location too long (max 300)")
        if len(data.get("root_cause", "")) > 1000:
            raise ValidationError("root_cause too long (max 1000)")

    def _allowed_fields(self) -> set:
        return {
            "corrective_actions",
            "damage_cost",
            "driver_id",
            "incident_id",
            "incident_type",
            "injuries_count",
            "investigation_status",
            "location",
            "notes",
            "preventable",
            "response_time_min",
            "root_cause",
            "severity",
            "tags",
            "vehicle_id",
            "weather_conditions",
            "witness_count",
        }

    def incident_overview(self) -> dict:
        """Overview of fleet incidents."""
        items = self.list_unbound()
        by_type: dict[str, int] = {}
        by_severity: dict[str, int] = {}
        total_cost = 0.0
        total_injuries = 0
        preventable_count = 0
        for item in items:
            itype = item.get("incident_type", "other")
            severity = item.get("severity", "minor")
            cost = float(item.get("damage_cost", 0))
            injuries = int(item.get("injuries_count", 0))
            preventable = item.get("preventable", False)
            by_type[itype] = by_type.get(itype, 0) + 1
            by_severity[severity] = by_severity.get(severity, 0) + 1
            total_cost += cost
            total_injuries += injuries
            if preventable:
                preventable_count += 1
        total = len(items)
        return {
            "total_incidents": total,
            "total_damage_cost": round(total_cost, 2),
            "total_injuries": total_injuries,
            "preventable_pct": (round(preventable_count / total * 100, 1) if total > 0 else 0.0),
            "by_type": by_type,
            "by_severity": by_severity,
        }

    def root_cause_distribution(self) -> dict:
        """Analyze root cause distribution."""
        items = self.list_unbound()
        by_cause: dict[str, dict] = {}
        for item in items:
            cause = item.get("root_cause", "unknown")
            cost = float(item.get("damage_cost", 0))
            if cause not in by_cause:
                by_cause[cause] = {
                    "count": 0,
                    "total_cost": 0.0,
                }
            by_cause[cause]["count"] += 1
            by_cause[cause]["total_cost"] += cost
        result: list[dict] = []
        for cause, data in by_cause.items():
            result.append(
                {
                    "root_cause": cause[:100],
                    "incidents": data["count"],
                    "total_cost": round(data["total_cost"], 2),
                }
            )
        result.sort(key=lambda x: x["incidents"], reverse=True)
        return {"root_causes": result[:15]}

    def response_time_analysis(self) -> dict:
        """Analyze incident response times."""
        items = self.list_unbound()
        response_times: list[float] = []
        by_severity: dict[str, list[float]] = {}
        for item in items:
            rt = float(item.get("response_time_min", 0))
            severity = item.get("severity", "minor")
            if rt > 0:
                response_times.append(rt)
                if severity not in by_severity:
                    by_severity[severity] = []
                by_severity[severity].append(rt)
        severity_avg: dict[str, float] = {}
        for sev, times in by_severity.items():
            severity_avg[sev] = round(sum(times) / len(times), 1)
        avg_rt = round(sum(response_times) / len(response_times), 1) if response_times else 0.0
        return {
            "avg_response_time_min": avg_rt,
            "fastest_min": (round(min(response_times), 1) if response_times else 0.0),
            "slowest_min": (round(max(response_times), 1) if response_times else 0.0),
            "by_severity": severity_avg,
        }

    def driver_incident_profile(self) -> dict:
        """Profile drivers by incident involvement."""
        items = self.list_unbound()
        by_driver: dict[str, dict] = {}
        for item in items:
            did = item.get("driver_id", "unknown")
            cost = float(item.get("damage_cost", 0))
            preventable = item.get("preventable", False)
            if did not in by_driver:
                by_driver[did] = {
                    "incidents": 0,
                    "total_cost": 0.0,
                    "preventable": 0,
                }
            by_driver[did]["incidents"] += 1
            by_driver[did]["total_cost"] += cost
            if preventable:
                by_driver[did]["preventable"] += 1
        result: list[dict] = []
        for did, data in by_driver.items():
            result.append(
                {
                    "driver_id": did,
                    "incidents": data["incidents"],
                    "total_cost": round(data["total_cost"], 2),
                    "preventable": data["preventable"],
                }
            )
        result.sort(key=lambda x: x["incidents"], reverse=True)
        return {"driver_profiles": result[:10]}

    def close_investigation(self, incident_id: str, root_cause: str) -> dict:
        """Close an incident investigation with root cause."""
        if len(root_cause) > 1000:
            raise ValidationError("Root cause too long (max 1000)")
        with self._guarded_write("close_investigation", incident_id) as items:
            item = next((i for i in items if i["id"] == incident_id), None)
            if not item:
                raise NotFoundError(f"Incident {incident_id} not found")
            item["root_cause"] = root_cause
            item["investigation_status"] = "closed"
            item["updated_at"] = current_timestamp()
        self._audit(
            "close_investigation",
            incident_id,
            {"root_cause_length": len(root_cause)},
        )
        return item
