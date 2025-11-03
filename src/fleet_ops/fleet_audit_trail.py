"""Fleet audit trail and compliance logging."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetAuditTrailManager(BaseManager):
    """Fleet audit trail and compliance event logging."""

    COLLECTION_NAME = "fleet_audit_trail"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"event_type", "entity_type", "entity_id"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("event_type", "")) > 100:
            raise ValidationError("event_type too long (max 100)")
        if len(data.get("entity_type", "")) > 100:
            raise ValidationError("entity_type too long (max 100)")
        if len(data.get("entity_id", "")) > 100:
            raise ValidationError("entity_id too long (max 100)")
        if len(data.get("description", "")) > 2000:
            raise ValidationError("description too long (max 2000)")

    def _allowed_fields(self) -> set:
        return {
            "action_taken",
            "affected_records",
            "change_summary",
            "compliance_category",
            "department",
            "description",
            "entity_id",
            "entity_type",
            "event_type",
            "ip_address",
            "new_value",
            "notes",
            "old_value",
            "performed_by",
            "result",
            "risk_level",
            "session_id",
            "severity",
            "source_system",
            "tags",
        }

    def compliance_event_summary(self) -> dict:
        """Summarize compliance-relevant events."""
        items = self.list_unbound()
        by_category: dict[str, int] = {}
        by_severity: dict[str, int] = {}
        by_result: dict[str, int] = {}
        total_changes = 0
        for item in items:
            category = item.get("compliance_category", "general")
            severity = item.get("severity", "info")
            result = item.get("result", "success")
            affected = int(item.get("affected_records", 0))
            by_category[category] = by_category.get(category, 0) + 1
            by_severity[severity] = by_severity.get(severity, 0) + 1
            by_result[result] = by_result.get(result, 0) + 1
            total_changes += affected
        return {
            "total_events": len(items),
            "total_records_affected": total_changes,
            "by_compliance_category": by_category,
            "by_severity": by_severity,
            "by_result": by_result,
        }

    def change_tracking_report(self) -> dict:
        """Track all data changes across the fleet system."""
        items = self.list_unbound()
        by_entity: dict[str, dict] = {}
        by_user: dict[str, int] = {}
        for item in items:
            etype = item.get("entity_type", "unknown")
            user = item.get("performed_by", "system")
            has_change = bool(item.get("old_value") or item.get("new_value"))
            if etype not in by_entity:
                by_entity[etype] = {
                    "total": 0,
                    "with_changes": 0,
                }
            by_entity[etype]["total"] += 1
            if has_change:
                by_entity[etype]["with_changes"] += 1
            by_user[user] = by_user.get(user, 0) + 1
        entity_summary: list[dict] = []
        for etype, data in by_entity.items():
            entity_summary.append(
                {
                    "entity_type": etype,
                    "total_events": data["total"],
                    "data_changes": data["with_changes"],
                    "change_rate": (
                        round(
                            data["with_changes"] / data["total"] * 100,
                            1,
                        )
                        if data["total"] > 0
                        else 0.0
                    ),
                }
            )
        entity_summary.sort(key=lambda x: x["total_events"], reverse=True)
        user_ranking = sorted(
            [{"user": k, "events": v} for k, v in by_user.items()],
            key=lambda x: x["events"],  # type: ignore[arg-type,return-value]
            reverse=True,
        )
        return {
            "by_entity_type": entity_summary,
            "top_users": user_ranking[:10],
        }

    def risk_event_analysis(self) -> dict:
        """Analyze high-risk audit events."""
        items = self.list_unbound()
        risk_events: list[dict] = []
        by_risk: dict[str, int] = {}
        for item in items:
            risk = item.get("risk_level", "low")
            by_risk[risk] = by_risk.get(risk, 0) + 1
            if risk in ("high", "critical"):
                risk_events.append(
                    {
                        "event_type": item.get("event_type", ""),
                        "entity_type": item.get("entity_type", ""),
                        "entity_id": item.get("entity_id", ""),
                        "risk_level": risk,
                        "performed_by": item.get("performed_by", ""),
                        "description": item.get("description", "")[:200],
                    }
                )
        risk_events.sort(key=lambda x: 0 if x["risk_level"] == "critical" else 1)
        total = len(items)
        high_risk = by_risk.get("high", 0) + by_risk.get("critical", 0)
        return {
            "total_events": total,
            "high_risk_events": high_risk,
            "high_risk_pct": (round(high_risk / total * 100, 1) if total > 0 else 0.0),
            "risk_distribution": by_risk,
            "recent_high_risk": risk_events[:10],
        }

    def source_system_report(self) -> dict:
        """Report on events by source system."""
        items = self.list_unbound()
        by_source: dict[str, dict] = {}
        for item in items:
            source = item.get("source_system", "manual")
            result = item.get("result", "success")
            if source not in by_source:
                by_source[source] = {
                    "total": 0,
                    "success": 0,
                    "failure": 0,
                }
            by_source[source]["total"] += 1
            if result == "success":
                by_source[source]["success"] += 1
            else:
                by_source[source]["failure"] += 1
        result_list: list[dict] = []
        for source, data in by_source.items():
            result_list.append(
                {
                    "source_system": source,
                    "total_events": data["total"],
                    "success_rate": (
                        round(
                            data["success"] / data["total"] * 100,
                            1,
                        )
                        if data["total"] > 0
                        else 0.0
                    ),
                }
            )
        result_list.sort(key=lambda x: x["total_events"], reverse=True)
        return {"source_systems": result_list}

    def flag_event(self, event_id: str, risk_level: str) -> dict:
        """Flag an audit event with a risk level."""
        valid_levels = {"low", "medium", "high", "critical"}
        if risk_level not in valid_levels:
            raise ValidationError(f"risk_level must be one of: {valid_levels}")
        with self._guarded_write("flag_event", event_id) as items:
            item = next(
                (i for i in items if i["id"] == event_id),
                None,
            )
            if not item:
                raise NotFoundError(f"Audit event {event_id} not found")
            item["risk_level"] = risk_level
            item["updated_at"] = current_timestamp()
        self._audit(
            "flag_event",
            event_id,
            {"risk_level": risk_level},
        )
        return item
