"""Fleet notification management and alerting."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetNotificationsManager(BaseManager):
    """Fleet notification management and alerting system."""

    COLLECTION_NAME = "fleet_notifications"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"recipient_id", "notification_type", "message"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("recipient_id", "")) > 100:
            raise ValidationError("recipient_id too long (max 100)")
        if len(data.get("notification_type", "")) > 100:
            raise ValidationError("notification_type too long (max 100)")
        if len(data.get("message", "")) > 2000:
            raise ValidationError("message too long (max 2000)")
        if len(data.get("subject", "")) > 300:
            raise ValidationError("subject too long (max 300)")

    def _allowed_fields(self) -> set:
        return {
            "acknowledged",
            "acknowledged_at",
            "channel",
            "delivery_status",
            "escalation_level",
            "expires_at",
            "group_id",
            "message",
            "notification_type",
            "priority",
            "read_at",
            "recipient_id",
            "recipient_type",
            "retry_count",
            "scheduled_for",
            "sender_id",
            "severity",
            "subject",
            "tags",
            "template_id",
            "notes",
        }

    def delivery_report(self) -> dict:
        """Generate notification delivery status report."""
        items = self.list_unbound()
        by_status: dict[str, int] = {}
        by_channel: dict[str, dict] = {}
        total_sent = 0
        total_failed = 0
        for item in items:
            status = item.get("delivery_status", "pending")
            channel = item.get("channel", "unknown")
            by_status[status] = by_status.get(status, 0) + 1
            if channel not in by_channel:
                by_channel[channel] = {
                    "sent": 0,
                    "failed": 0,
                    "pending": 0,
                }
            if status == "delivered":
                by_channel[channel]["sent"] += 1
                total_sent += 1
            elif status == "failed":
                by_channel[channel]["failed"] += 1
                total_failed += 1
            else:
                by_channel[channel]["pending"] += 1
        total = len(items)
        return {
            "total_notifications": total,
            "delivery_rate": (round(total_sent / total * 100, 1) if total > 0 else 0.0),
            "failure_rate": (round(total_failed / total * 100, 1) if total > 0 else 0.0),
            "by_status": by_status,
            "by_channel": by_channel,
        }

    def acknowledgment_tracking(self) -> dict:
        """Track notification acknowledgment rates."""
        items = self.list_unbound()
        acknowledged = 0
        unacknowledged = 0
        by_type: dict[str, dict] = {}
        by_priority: dict[str, dict] = {}
        for item in items:
            acked = item.get("acknowledged", False)
            ntype = item.get("notification_type", "other")
            priority = item.get("priority", "normal")
            if acked:
                acknowledged += 1
            else:
                unacknowledged += 1
            if ntype not in by_type:
                by_type[ntype] = {"acked": 0, "total": 0}
            by_type[ntype]["total"] += 1
            if acked:
                by_type[ntype]["acked"] += 1
            if priority not in by_priority:
                by_priority[priority] = {"acked": 0, "total": 0}
            by_priority[priority]["total"] += 1
            if acked:
                by_priority[priority]["acked"] += 1
        type_rates: dict[str, float] = {}
        for ntype, data in by_type.items():
            type_rates[ntype] = round(data["acked"] / data["total"] * 100, 1) if data["total"] > 0 else 0.0
        priority_rates: dict[str, float] = {}
        for pri, data in by_priority.items():
            priority_rates[pri] = round(data["acked"] / data["total"] * 100, 1) if data["total"] > 0 else 0.0
        total = len(items)
        return {
            "total_notifications": total,
            "acknowledged": acknowledged,
            "unacknowledged": unacknowledged,
            "ack_rate": (round(acknowledged / total * 100, 1) if total > 0 else 0.0),
            "by_type_rate": type_rates,
            "by_priority_rate": priority_rates,
        }

    def escalation_analysis(self) -> dict:
        """Analyze notification escalation patterns."""
        items = self.list_unbound()
        escalated = 0
        by_severity: dict[str, int] = {}
        retry_data: list[int] = []
        for item in items:
            level = int(item.get("escalation_level", 0))
            severity = item.get("severity", "info")
            retries = int(item.get("retry_count", 0))
            if level > 0:
                escalated += 1
            by_severity[severity] = by_severity.get(severity, 0) + 1
            retry_data.append(retries)
        total = len(items)
        avg_retries = round(sum(retry_data) / len(retry_data), 1) if retry_data else 0.0
        return {
            "total_notifications": total,
            "escalated": escalated,
            "escalation_rate": (round(escalated / total * 100, 1) if total > 0 else 0.0),
            "by_severity": by_severity,
            "avg_retry_count": avg_retries,
            "max_retries": max(retry_data) if retry_data else 0,
        }

    def recipient_volume(self) -> dict:
        """Analyze notification volume per recipient."""
        items = self.list_unbound()
        by_recipient: dict[str, dict] = {}
        for item in items:
            rid = item.get("recipient_id", "")
            rtype = item.get("recipient_type", "user")
            acked = item.get("acknowledged", False)
            if rid not in by_recipient:
                by_recipient[rid] = {
                    "total": 0,
                    "acknowledged": 0,
                    "type": rtype,
                }
            by_recipient[rid]["total"] += 1
            if acked:
                by_recipient[rid]["acknowledged"] += 1
        result: list[dict] = []
        for rid, data in by_recipient.items():
            ack_rate = (
                round(
                    data["acknowledged"] / data["total"] * 100,
                    1,
                )
                if data["total"] > 0
                else 0.0
            )
            result.append(
                {
                    "recipient_id": rid,
                    "recipient_type": data["type"],
                    "total_notifications": data["total"],
                    "ack_rate": ack_rate,
                }
            )
        result.sort(
            key=lambda x: x["total_notifications"],
            reverse=True,
        )
        return {
            "unique_recipients": len(result),
            "recipients": result[:15],
        }

    def mark_acknowledged(self, notification_id: str) -> dict:
        """Mark a notification as acknowledged."""
        with self._guarded_write("mark_acknowledged", notification_id) as items:
            item = next(
                (i for i in items if i["id"] == notification_id),
                None,
            )
            if not item:
                raise NotFoundError(f"Notification {notification_id} not found")
            item["acknowledged"] = True
            item["acknowledged_at"] = current_timestamp()
            item["updated_at"] = current_timestamp()
        self._audit("mark_acknowledged", notification_id, {})
        return item
