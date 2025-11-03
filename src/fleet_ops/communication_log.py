"""Domain manager for communication logs."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class CommunicationLogManager(BaseManager):
    """Manager for communication logs operations."""

    COLLECTION_NAME = "communication_logs"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"sender_id", "channel", "subject", "recipient_id"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(str(data.get("channel", ""))) > 30:
            raise ValidationError("channel too long (max 30)")
        if len(str(data.get("sender_id", ""))) > 50:
            raise ValidationError("sender_id too long (max 50)")
        if len(str(data.get("recipient_id", ""))) > 50:
            raise ValidationError("recipient_id too long (max 50)")
        if len(str(data.get("subject", ""))) > 200:
            raise ValidationError("subject too long (max 200)")
        if len(str(data.get("message_type", ""))) > 30:
            raise ValidationError("message_type too long (max 30)")
        if len(str(data.get("priority", ""))) > 20:
            raise ValidationError("priority too long (max 20)")
        if len(str(data.get("notes", ""))) > 500:
            raise ValidationError("notes too long (max 500)")
        if len(str(data.get("reference_id", ""))) > 50:
            raise ValidationError("reference_id too long (max 50)")

    def _allowed_fields(self) -> set[str]:
        return {"reference_id", "subject", "message_type", "sender_id", "channel", "priority", "notes", "recipient_id"}

    def mark_read(self, log_id: str, reader_id: str) -> dict:
        """Mark a communication as read."""
        if len(reader_id) > 50:
            raise ValidationError("reader_id too long (max 50)")
        with self._guarded_write("mark_read", log_id) as items:
            log = next((entry for entry in items if entry["id"] == log_id), None)
            if not log:
                raise NotFoundError(f"Log {log_id} not found")
            readers = log.get("read_by", [])
            if reader_id not in readers:
                readers.append(reader_id)
                log["read_by"] = readers
            log["read_at"] = current_timestamp()
            log["updated_at"] = current_timestamp()
        self._audit("mark_read", log_id, {"reader": reader_id})
        return log

    def mark_acknowledged(self, log_id: str, ack_id: str) -> dict:
        """Mark a communication as acknowledged (requires action confirmation)."""
        if len(ack_id) > 50:
            raise ValidationError("ack_id too long (max 50)")
        with self._guarded_write("acknowledge", log_id) as items:
            log = next((entry for entry in items if entry["id"] == log_id), None)
            if not log:
                raise NotFoundError(f"Log {log_id} not found")
            if log.get("acknowledged"):
                raise ValidationError("Already acknowledged")
            log["acknowledged"] = True
            log["acknowledged_by"] = ack_id
            log["acknowledged_at"] = current_timestamp()
            log["updated_at"] = current_timestamp()
        self._audit("acknowledge", log_id, {"by": ack_id})
        return log

    def get_unread_count(self, recipient_id: str) -> dict:
        """Get count of unread communications for a recipient."""
        if len(recipient_id) > 50:
            raise ValidationError("recipient_id too long (max 50)")
        logs = self.list_unbound()
        recipient_logs = [entry for entry in logs if entry.get("recipient_id") == recipient_id]
        unread = [entry for entry in recipient_logs if recipient_id not in entry.get("read_by", [])]
        unack = [entry for entry in recipient_logs if not entry.get("acknowledged")]
        by_channel: dict[str, int] = {}
        for entry in unread:
            ch = entry.get("channel", "unknown")
            by_channel[ch] = by_channel.get(ch, 0) + 1
        by_priority: dict[str, int] = {}
        for entry in unread:
            pr = entry.get("priority", "normal")
            by_priority[pr] = by_priority.get(pr, 0) + 1
        return {
            "recipient_id": recipient_id,
            "total": len(recipient_logs),
            "unread": len(unread),
            "unacknowledged": len(unack),
            "by_channel": by_channel,
            "by_priority": by_priority,
        }

    def get_communication_stats(self, days: int = 30) -> dict:
        """Get communication volume statistics."""
        if days < 1 or days > 365:
            raise ValidationError("days must be between 1 and 365")
        logs = self.list_unbound()
        by_channel: dict[str, int] = {}
        by_type: dict[str, int] = {}
        for entry in logs:
            ch = entry.get("channel", "unknown")
            by_channel[ch] = by_channel.get(ch, 0) + 1
            mt = entry.get("message_type", "general")
            by_type[mt] = by_type.get(mt, 0) + 1
        acknowledged = sum(1 for entry in logs if entry.get("acknowledged"))
        return {
            "total_communications": len(logs),
            "acknowledged": acknowledged,
            "ack_rate": round(acknowledged / max(len(logs), 1) * 100, 1),
            "by_channel": by_channel,
            "by_type": by_type,
            "avg_per_day": round(len(logs) / max(days, 1), 1),
        }
