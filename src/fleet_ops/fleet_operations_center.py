"""Fleet operations center and command dashboard."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetOperationsCenterManager(BaseManager):
    """Fleet operations center command and control."""

    COLLECTION_NAME = "fleet_ops_center"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"event_name", "event_category", "reported_by"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("event_name", "")) > 300:
            raise ValidationError("event_name too long (max 300)")
        if len(data.get("event_category", "")) > 100:
            raise ValidationError("event_category too long (max 100)")
        if len(data.get("reported_by", "")) > 200:
            raise ValidationError("reported_by too long (max 200)")
        if len(data.get("resolution_notes", "")) > 2000:
            raise ValidationError("resolution_notes too long (max 2000)")

    def _allowed_fields(self) -> set:
        return {
            "affected_routes",
            "affected_vehicles_count",
            "assigned_to",
            "escalation_level",
            "event_category",
            "event_name",
            "geographic_area",
            "impact_score",
            "notes",
            "reported_by",
            "resolution_notes",
            "resolution_time_minutes",
            "response_team",
            "severity",
            "sla_met",
            "tags",
            "weather_related",
        }

    def operational_overview(self) -> dict:
        """Generate operations center dashboard."""
        items = self.list_unbound()
        by_category: dict[str, int] = {}
        by_severity: dict[str, int] = {}
        total_impact = 0.0
        total_vehicles_affected = 0
        sla_met_count = 0
        sla_total = 0
        for item in items:
            category = item.get("event_category", "other")
            severity = item.get("severity", "low")
            impact = float(item.get("impact_score", 0))
            vehicles = int(item.get("affected_vehicles_count", 0))
            sla = item.get("sla_met")
            by_category[category] = by_category.get(category, 0) + 1
            by_severity[severity] = by_severity.get(severity, 0) + 1
            total_impact += impact
            total_vehicles_affected += vehicles
            if sla is not None:
                sla_total += 1
                if sla:
                    sla_met_count += 1
        return {
            "total_events": len(items),
            "total_impact_score": round(total_impact, 1),
            "total_vehicles_affected": total_vehicles_affected,
            "sla_compliance_pct": (round(sla_met_count / sla_total * 100, 1) if sla_total > 0 else 0.0),
            "by_category": by_category,
            "by_severity": by_severity,
        }

    def response_performance(self) -> dict:
        """Analyze operations response performance."""
        items = self.list_unbound()
        response_times: list[float] = []
        by_team: dict[str, dict] = {}
        for item in items:
            rt = float(item.get("resolution_time_minutes", 0))
            team = item.get("response_team", "unassigned")
            sla = item.get("sla_met", False)
            if rt > 0:
                response_times.append(rt)
            if team not in by_team:
                by_team[team] = {
                    "events": 0,
                    "total_time": 0.0,
                    "sla_met": 0,
                }
            by_team[team]["events"] += 1
            if rt > 0:
                by_team[team]["total_time"] += rt
            if sla:
                by_team[team]["sla_met"] += 1
        team_performance: list[dict] = []
        for team, data in by_team.items():
            count = data["events"]
            avg_time = round(data["total_time"] / count, 1) if count > 0 else 0.0
            sla_pct = round(data["sla_met"] / count * 100, 1)
            team_performance.append(
                {
                    "team": team,
                    "events_handled": count,
                    "avg_resolution_min": avg_time,
                    "sla_compliance_pct": sla_pct,
                }
            )
        team_performance.sort(
            key=lambda x: x["sla_compliance_pct"],
            reverse=True,
        )
        avg_response = (
            round(
                sum(response_times) / len(response_times),
                1,
            )
            if response_times
            else 0.0
        )
        return {
            "avg_resolution_min": avg_response,
            "fastest_resolution_min": (round(min(response_times), 1) if response_times else 0.0),
            "slowest_resolution_min": (round(max(response_times), 1) if response_times else 0.0),
            "team_performance": team_performance,
        }

    def geographic_analysis(self) -> dict:
        """Analyze events by geographic area."""
        items = self.list_unbound()
        by_area: dict[str, dict] = {}
        weather_count = 0
        for item in items:
            area = item.get("geographic_area", "unknown")
            impact = float(item.get("impact_score", 0))
            weather = item.get("weather_related", False)
            if area not in by_area:
                by_area[area] = {
                    "events": 0,
                    "total_impact": 0.0,
                    "weather_events": 0,
                }
            by_area[area]["events"] += 1
            by_area[area]["total_impact"] += impact
            if weather:
                by_area[area]["weather_events"] += 1
                weather_count += 1
        result: list[dict] = []
        for area, data in by_area.items():
            result.append(
                {
                    "area": area,
                    "events": data["events"],
                    "total_impact": round(data["total_impact"], 1),
                    "weather_events": data["weather_events"],
                }
            )
        result.sort(key=lambda x: x["events"], reverse=True)
        total = len(items)
        return {
            "total_events": total,
            "weather_related_pct": (round(weather_count / total * 100, 1) if total > 0 else 0.0),
            "by_geographic_area": result[:15],
        }

    def escalation_tracking(self) -> dict:
        """Track event escalation patterns."""
        items = self.list_unbound()
        escalation_levels: list[int] = []
        escalated_events: list[dict] = []
        for item in items:
            level = int(item.get("escalation_level", 0))
            escalation_levels.append(level)
            if level >= 2:
                escalated_events.append(
                    {
                        "event_name": item.get("event_name", ""),
                        "category": item.get("event_category", ""),
                        "escalation_level": level,
                        "severity": item.get("severity", ""),
                        "assigned_to": item.get("assigned_to", ""),
                    }
                )
        escalated_events.sort(
            key=lambda x: x["escalation_level"],
            reverse=True,
        )
        avg_escalation = (
            round(
                sum(escalation_levels) / len(escalation_levels),
                2,
            )
            if escalation_levels
            else 0.0
        )
        return {
            "total_events": len(items),
            "avg_escalation_level": avg_escalation,
            "highly_escalated": len(escalated_events),
            "escalated_events": escalated_events[:10],
        }

    def resolve_event(self, event_id: str, resolution_notes: str) -> dict:
        """Resolve an operations center event."""
        if len(resolution_notes) > 2000:
            raise ValidationError("Resolution notes too long (max 2000)")
        with self._guarded_write("resolve_event", event_id) as items:
            item = next(
                (i for i in items if i["id"] == event_id),
                None,
            )
            if not item:
                raise NotFoundError(f"Event {event_id} not found")
            item["resolution_notes"] = resolution_notes
            item["updated_at"] = current_timestamp()
        self._audit(
            "resolve_event",
            event_id,
            {"notes_length": len(resolution_notes)},
        )
        return item
