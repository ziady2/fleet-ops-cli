"""Notification rules for route optimization domain."""

from datetime import datetime, timedelta

from .utils import current_timestamp


def check_distance_saved_km_threshold(items: list[dict], threshold: float = 100) -> list[dict]:
    """Find optimizations exceeding significant savings threshold (100 km)."""
    alerts: list[dict] = []
    for item in items:
        val = item.get("distance_saved_km")
        if isinstance(val, (int, float)) and val > threshold:
            alerts.append(
                {
                    "id": item.get("id", ""),
                    "type": "significant savings",
                    "value": val,
                    "threshold": threshold,
                    "exceeded_by": round(val - threshold, 2),
                    "severity": "critical" if val > threshold * 1.5 else "warning",
                    "timestamp": current_timestamp(),
                }
            )
    return alerts


def check_expiring_optimizations(items: list[dict], days_ahead: int = 30) -> list[dict]:
    """Find optimizations with computed_at expiring within the given number of days."""
    cutoff = (datetime.utcnow() + timedelta(days=days_ahead)).isoformat()
    now = datetime.utcnow().isoformat()
    expiring: list[dict] = []
    for item in items:
        date_val = item.get("computed_at", "")
        if date_val and now <= date_val <= cutoff:
            expiring.append(
                {
                    "id": item.get("id", ""),
                    "type": "expiring",
                    "computed_at": date_val,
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


def build_optimization_alert(item: dict, alert_type: str, message: str, severity: str = "warning") -> dict:
    """Build a standardized alert object for a optimization."""
    return {
        "alert_id": f"alert-{item.get('id', '?')[:8]}-{alert_type}",
        "entity_id": item.get("id", ""),
        "entity_type": "optimization",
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


def check_missing_optimization_data(items: list[dict], required_fields: list[str]) -> list[dict]:
    """Find optimizations with missing data in required fields."""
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


def generate_optimization_summary_notification(items: list[dict]) -> dict:
    """Generate a summary notification with key metrics."""
    total = len(items)
    numeric_values = [
        float(i.get("distance_saved_km", 0)) for i in items if isinstance(i.get("distance_saved_km"), (int, float))
    ]
    avg_val = sum(numeric_values) / len(numeric_values) if numeric_values else 0
    return {
        "notification_type": "daily_summary",
        "entity_type": "optimization",
        "total_count": total,
        "avg_distance_saved_km": round(avg_val, 2),
        "timestamp": current_timestamp(),
    }
