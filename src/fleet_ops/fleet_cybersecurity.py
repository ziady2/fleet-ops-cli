"""Fleet cybersecurity and threat management."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetCybersecurityManager(BaseManager):
    """Fleet cybersecurity and threat management."""

    COLLECTION_NAME = "fleet_cybersecurity"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"threat_type", "source", "severity"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("threat_type", "")) > 200:
            raise ValidationError("threat_type too long (max 200)")
        if len(data.get("source", "")) > 300:
            raise ValidationError("source too long (max 300)")
        if len(data.get("severity", "")) > 50:
            raise ValidationError("severity too long (max 50)")
        valid_severities = {"low", "medium", "high", "critical"}
        if data.get("severity", "") not in valid_severities:
            raise ValidationError(f"severity must be one of: {valid_severities}")

    def _allowed_fields(self) -> set:
        return {
            "affected_systems",
            "affected_vehicles",
            "attack_vector",
            "containment_status",
            "detection_method",
            "evidence_collected",
            "impact_assessment",
            "incident_response_time_min",
            "investigation_status",
            "mitigation_applied",
            "notes",
            "remediation_cost",
            "resolved_at",
            "severity",
            "source",
            "tags",
            "threat_type",
            "vulnerability_id",
        }

    def threat_landscape(self) -> dict:
        """Analyze current fleet cybersecurity threat landscape."""
        items = self.list_unbound()
        by_type: dict[str, int] = {}
        by_severity: dict[str, int] = {}
        by_vector: dict[str, int] = {}
        active_threats = 0
        for item in items:
            ttype = item.get("threat_type", "unknown")
            severity = item.get("severity", "unknown")
            vector = item.get("attack_vector", "unknown")
            contained = item.get("containment_status", "")
            by_type[ttype] = by_type.get(ttype, 0) + 1
            by_severity[severity] = by_severity.get(severity, 0) + 1
            by_vector[vector] = by_vector.get(vector, 0) + 1
            if contained != "contained":
                active_threats += 1
        return {
            "total_threats": len(items),
            "active_threats": active_threats,
            "by_threat_type": by_type,
            "by_severity": by_severity,
            "by_attack_vector": by_vector,
        }

    def incident_response_metrics(self) -> dict:
        """Analyze incident response time and effectiveness."""
        items = self.list_unbound()
        response_times: list[float] = []
        by_severity_time: dict[str, list[float]] = {}
        resolved = 0
        unresolved = 0
        for item in items:
            rt = float(item.get("incident_response_time_min", 0))
            severity = item.get("severity", "unknown")
            resolved_at = item.get("resolved_at", "")
            if rt > 0:
                response_times.append(rt)
                if severity not in by_severity_time:
                    by_severity_time[severity] = []
                by_severity_time[severity].append(rt)
            if resolved_at:
                resolved += 1
            else:
                unresolved += 1
        severity_avg: dict[str, float] = {}
        for sev, times in by_severity_time.items():
            severity_avg[sev] = round(sum(times) / len(times), 1)
        avg_response = (
            round(
                sum(response_times) / len(response_times),
                1,
            )
            if response_times
            else 0.0
        )
        total = len(items)
        return {
            "total_incidents": total,
            "resolved": resolved,
            "unresolved": unresolved,
            "resolution_rate": (round(resolved / total * 100, 1) if total > 0 else 0.0),
            "avg_response_time_min": avg_response,
            "response_by_severity": severity_avg,
        }

    def vulnerability_assessment(self) -> dict:
        """Assess fleet system vulnerabilities."""
        items = self.list_unbound()
        by_status: dict[str, int] = {}
        total_cost = 0.0
        affected_vehicles_set: set[str] = set()
        affected_systems_set: set[str] = set()
        for item in items:
            inv_status = item.get("investigation_status", "open")
            cost = float(item.get("remediation_cost", 0))
            vehicles = item.get("affected_vehicles", "")
            systems = item.get("affected_systems", "")
            by_status[inv_status] = by_status.get(inv_status, 0) + 1
            total_cost += cost
            if vehicles:
                affected_vehicles_set.add(vehicles)
            if systems:
                affected_systems_set.add(systems)
        return {
            "total_vulnerabilities": len(items),
            "by_investigation_status": by_status,
            "total_remediation_cost": round(total_cost, 2),
            "affected_vehicles": len(affected_vehicles_set),
            "affected_systems": len(affected_systems_set),
        }

    def containment_report(self) -> dict:
        """Report on threat containment effectiveness."""
        items = self.list_unbound()
        contained = 0
        not_contained = 0
        mitigated = 0
        evidence_collected = 0
        for item in items:
            status = item.get("containment_status", "")
            mitigation = item.get("mitigation_applied", "")
            evidence = item.get("evidence_collected", False)
            if status == "contained":
                contained += 1
            else:
                not_contained += 1
            if mitigation:
                mitigated += 1
            if evidence:
                evidence_collected += 1
        total = len(items)
        return {
            "total_threats": total,
            "contained": contained,
            "not_contained": not_contained,
            "containment_rate": (round(contained / total * 100, 1) if total > 0 else 0.0),
            "mitigation_rate": (round(mitigated / total * 100, 1) if total > 0 else 0.0),
            "evidence_rate": (round(evidence_collected / total * 100, 1) if total > 0 else 0.0),
        }

    def mark_contained(self, threat_id: str, mitigation: str) -> dict:
        """Mark a threat as contained with mitigation details."""
        if not mitigation or len(mitigation) > 500:
            raise ValidationError("Mitigation details required (max 500)")
        with self._guarded_write("mark_contained", threat_id) as items:
            item = next(
                (i for i in items if i["id"] == threat_id),
                None,
            )
            if not item:
                raise NotFoundError(f"Threat {threat_id} not found")
            item["containment_status"] = "contained"
            item["mitigation_applied"] = mitigation
            item["resolved_at"] = current_timestamp()
            item["updated_at"] = current_timestamp()
        self._audit(
            "mark_contained",
            threat_id,
            {"mitigation": mitigation[:100]},
        )
        return item
