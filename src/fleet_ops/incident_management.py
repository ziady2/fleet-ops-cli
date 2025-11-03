"""Fleet incident management and response tracking."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class IncidentManagementManager(BaseManager):
    """Fleet incident management and response tracking."""

    COLLECTION_NAME = "incidents"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"incident_type", "reported_by", "severity"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("incident_type", "")) > 100:
            raise ValidationError("incident_type too long (max 100)")
        if len(data.get("reported_by", "")) > 200:
            raise ValidationError("reported_by too long (max 200)")
        if len(data.get("location", "")) > 500:
            raise ValidationError("location too long (max 500)")
        if len(data.get("description", "")) > 5000:
            raise ValidationError("description too long (max 5000)")

    def _allowed_fields(self) -> set:
        return {
            "corrective_actions",
            "cost_actual",
            "cost_estimate",
            "description",
            "downtime_hours",
            "driver_id",
            "immediate_actions",
            "incident_date",
            "incident_type",
            "injuries",
            "investigation_status",
            "investigator_name",
            "lessons_learned",
            "location",
            "notes",
            "preventive_actions",
            "property_damage",
            "regulatory_reported",
            "reported_by",
            "root_cause",
            "severity",
            "tags",
            "vehicle_id",
        }

    def incident_rate_analysis(self) -> dict:
        """Analyze incident rates by type, severity, and time period."""
        items = self.list_unbound()
        by_type: dict[str, int] = {}
        by_severity: dict[str, int] = {}
        by_month: dict[str, int] = {}
        total_downtime = 0.0
        total_cost = 0.0
        injuries_total = 0
        for item in items:
            itype = item.get("incident_type", "unknown")
            sev = item.get("severity", "unknown")
            date = item.get("incident_date", "")
            by_type[itype] = by_type.get(itype, 0) + 1
            by_severity[sev] = by_severity.get(sev, 0) + 1
            if len(date) >= 7:
                month = date[:7]
                by_month[month] = by_month.get(month, 0) + 1
            total_downtime += float(item.get("downtime_hours", 0))
            cost = float(item.get("cost_actual", 0))
            if cost == 0:
                cost = float(item.get("cost_estimate", 0))
            total_cost += cost
            injuries_total += int(item.get("injuries", 0))
        total = len(items)
        return {
            "total_incidents": total,
            "by_type": by_type,
            "by_severity": by_severity,
            "by_month": dict(sorted(by_month.items())),
            "total_downtime_hours": round(total_downtime, 1),
            "total_cost": round(total_cost, 2),
            "avg_cost_per_incident": (round(total_cost / total, 2) if total > 0 else 0.0),
            "total_injuries": injuries_total,
        }

    def investigation_status_report(self) -> dict:
        """Report on investigation status across all incidents."""
        items = self.list_unbound()
        open_investigations = 0
        closed = 0
        pending = 0
        by_investigator: dict[str, int] = {}
        for item in items:
            status = item.get("investigation_status", "pending")
            if status in ("open", "in_progress"):
                open_investigations += 1
            elif status in ("closed", "completed"):
                closed += 1
            else:
                pending += 1
            inv = item.get("investigator_name", "")
            if inv:
                by_investigator[inv] = by_investigator.get(inv, 0) + 1
        total = len(items)
        return {
            "total_incidents": total,
            "open_investigations": open_investigations,
            "closed": closed,
            "pending": pending,
            "closure_rate": (round(closed / total * 100, 1) if total > 0 else 0.0),
            "by_investigator": by_investigator,
        }

    def root_cause_analysis(self) -> dict:
        """Analyze root causes across all incidents."""
        items = self.list_unbound()
        causes: dict[str, dict] = {}
        for item in items:
            cause = item.get("root_cause", "unidentified")
            if cause not in causes:
                causes[cause] = {
                    "count": 0,
                    "total_cost": 0.0,
                    "total_downtime": 0.0,
                }
            causes[cause]["count"] += 1
            cost = float(item.get("cost_actual", 0))
            if cost == 0:
                cost = float(item.get("cost_estimate", 0))
            causes[cause]["total_cost"] += cost
            causes[cause]["total_downtime"] += float(item.get("downtime_hours", 0))
        result: list[dict] = []
        for cause, data in causes.items():
            result.append(
                {
                    "root_cause": cause,
                    "incidents": data["count"],
                    "total_cost": round(data["total_cost"], 2),
                    "total_downtime_hours": round(data["total_downtime"], 1),
                    "avg_cost": round(
                        data["total_cost"] / data["count"],
                        2,
                    ),
                }
            )
        result.sort(key=lambda x: x["incidents"], reverse=True)
        total = len(items)
        identified = sum(1 for i in items if i.get("root_cause") and i["root_cause"] != "unidentified")
        return {
            "causes": result,
            "identification_rate": (round(identified / total * 100, 1) if total > 0 else 0.0),
            "top_cause": (result[0]["root_cause"] if result else ""),
        }

    def downtime_impact(self) -> dict:
        """Calculate financial impact of incident downtime."""
        items = self.list_unbound()
        by_vehicle: dict[str, float] = {}
        by_type: dict[str, float] = {}
        total_downtime = 0.0
        hourly_cost = 150.0
        for item in items:
            hours = float(item.get("downtime_hours", 0))
            vid = item.get("vehicle_id", "")
            itype = item.get("incident_type", "unknown")
            total_downtime += hours
            if vid:
                by_vehicle[vid] = by_vehicle.get(vid, 0) + hours
            by_type[itype] = by_type.get(itype, 0) + hours
        worst_vehicles = sorted(
            by_vehicle.items(),
            key=lambda x: x[1],
            reverse=True,
        )[:5]
        return {
            "total_downtime_hours": round(total_downtime, 1),
            "estimated_lost_revenue": round(total_downtime * hourly_cost, 2),
            "avg_downtime_per_incident": (round(total_downtime / len(items), 1) if items else 0.0),
            "by_incident_type": {k: round(v, 1) for k, v in by_type.items()},
            "worst_affected_vehicles": [
                {
                    "vehicle_id": v,
                    "downtime_hours": round(h, 1),
                }
                for v, h in worst_vehicles
            ],
        }

    def close_investigation(
        self,
        incident_id: str,
        root_cause: str,
        lessons_learned: str,
    ) -> dict:
        """Close an incident investigation with findings."""
        if not root_cause or len(root_cause) > 500:
            raise ValidationError("Root cause required (max 500 chars)")
        with self._guarded_write("close_investigation", incident_id) as items:
            item = next(
                (i for i in items if i["id"] == incident_id),
                None,
            )
            if not item:
                raise NotFoundError(f"Incident {incident_id} not found")
            item["root_cause"] = root_cause
            item["lessons_learned"] = lessons_learned[:2000] if lessons_learned else ""
            item["investigation_status"] = "closed"
            item["updated_at"] = current_timestamp()
        self._audit(
            "close_investigation",
            incident_id,
            {"root_cause": root_cause},
        )
        return item
