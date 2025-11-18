"""Notification rules for maintenance scheduling domain."""

from datetime import datetime, timedelta

from .utils import current_timestamp


def check_cost_estimate_threshold(items: list[dict], threshold: float = 5000) -> list[dict]:
    """Find maintenance records exceeding expensive threshold (5000 USD)."""
    alerts: list[dict] = []
    for item in items:
        val = item.get("cost_estimate")
        if isinstance(val, (int, float)) and val > threshold:
            alerts.append(
                {
                    "id": item.get("id", ""),
                    "type": "expensive",
                    "value": val,
                    "threshold": threshold,
                    "exceeded_by": round(val - threshold, 2),
                    "severity": "critical" if val > threshold * 1.5 else "warning",
                    "timestamp": current_timestamp(),
                }
            )
    return alerts


def check_expiring_maintenance_records(items: list[dict], days_ahead: int = 30) -> list[dict]:
    """Find maintenance records with scheduled_date expiring within the given number of days."""
    cutoff = (datetime.utcnow() + timedelta(days=days_ahead)).isoformat()
    now = datetime.utcnow().isoformat()
    expiring: list[dict] = []
    for item in items:
        date_val = item.get("scheduled_date", "")
        if date_val and now <= date_val <= cutoff:
            expiring.append(
                {
                    "id": item.get("id", ""),
                    "type": "expiring",
                    "scheduled_date": date_val,
                    "days_until": _days_between(now, date_val),
                    "severity": "critical" if _days_between(now, date_val) < 7 else "warning",
                }
            )
    return expiring


def _days_between(date_a: str, date_b: str) -> int:
    """Calculate days between two ISO date strings."""
    try:
        a = datetime.fromisoformat(date_a.replace("Z", "+00:00").split("T")[0])
        b = datetime.fromisoformat(date_b.replace("Z", "+00:00").split("T")[0])
        return abs((b - a).days)
    except (ValueError, TypeError):
        return 0


def build_maintenance_alert(item: dict, alert_type: str, message: str, severity: str = "warning") -> dict:
    """Build a standardized alert object for a maintenance."""
    return {
        "alert_id": f"alert-{item.get('id', '?')[:8]}-{alert_type}",
        "entity_id": item.get("id", ""),
        "entity_type": "maintenance",
        "alert_type": alert_type,
        "message": message,
        "severity": severity,
        "timestamp": current_timestamp(),
        "acknowledged": False,
    }


def aggregate_alerts(alerts: list[dict]) -> dict:
    """Aggregate alerts by severity and type."""
    by_severity: dict[str, int] = {}
    by_type: dict[str, int] = {}
    for alert in alerts:
        sev = alert.get("severity", "unknown")
        atype = alert.get("alert_type", "unknown")
        by_severity[sev] = by_severity.get(sev, 0) + 1
        by_type[atype] = by_type.get(atype, 0) + 1
    return {
        "total": len(alerts),
        "by_severity": by_severity,
        "by_type": by_type,
        "has_critical": by_severity.get("critical", 0) > 0,
    }


def check_missing_maintenance_data(items: list[dict], required_fields: list[str]) -> list[dict]:
    """Find maintenance records with missing data in required fields."""
    incomplete: list[dict] = []
    for item in items:
        missing = [f for f in required_fields if not item.get(f)]
        if missing:
            incomplete.append(
                {
                    "id": item.get("id", ""),
                    "missing_fields": missing,
                    "completion_pct": round((1 - len(missing) / len(required_fields)) * 100, 1),
                }
            )
    return incomplete


def generate_maintenance_summary_notification(items: list[dict]) -> dict:
    """Generate a summary notification with key metrics."""
    total = len(items)
    numeric_values = [
        float(i.get("cost_estimate", 0)) for i in items if isinstance(i.get("cost_estimate"), (int, float))
    ]
    avg_val = sum(numeric_values) / len(numeric_values) if numeric_values else 0
    return {
        "notification_type": "daily_summary",
        "entity_type": "maintenance",
        "total_count": total,
        "avg_cost_estimate": round(avg_val, 2),
        "timestamp": current_timestamp(),
    }
