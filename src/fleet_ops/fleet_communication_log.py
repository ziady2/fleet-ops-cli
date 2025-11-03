"""Fleet domain module: FleetCommunicationLogManager."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetCommunicationLogManager(BaseManager):
    """Manager for fleet communication log operations."""

    COLLECTION_NAME = "fleet_communication_log"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"channel", "message_type", "receiver_id", "sender_id"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("sender_id", "")) > 50:
            raise ValidationError("sender_id too long (max 50)")
        if len(data.get("receiver_id", "")) > 50:
            raise ValidationError("receiver_id too long (max 50)")
        if len(data.get("channel", "")) > 50:
            raise ValidationError("channel too long (max 50)")
        if len(data.get("message_type", "")) > 50:
            raise ValidationError("message_type too long (max 50)")
        if len(data.get("subject", "")) > 300:
            raise ValidationError("subject too long (max 300)")
        if len(data.get("body_preview", "")) > 500:
            raise ValidationError("body_preview too long (max 500)")
        if len(data.get("priority", "")) > 20:
            raise ValidationError("priority too long (max 20)")
        if len(data.get("thread_id", "")) > 50:
            raise ValidationError("thread_id too long (max 50)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        return {
            "attachment_count",
            "body_preview",
            "channel",
            "escalated",
            "message_type",
            "notes",
            "priority",
            "read_at",
            "receiver_id",
            "response_time_minutes",
            "sender_id",
            "subject",
            "tags",
            "thread_id",
        }

    def mark_read(self, message_id: str, response_minutes: int) -> dict:
        if response_minutes < 0:
            raise ValidationError("Response time cannot be negative")
        with self._guarded_write("mark_read", message_id) as items:
            item = next((i for i in items if i["id"] == message_id), None)
            if not item:
                raise NotFoundError(f"FleetCommunicationLogManager item {message_id} not found")
            item["read_at"] = current_timestamp()
            item["response_time_minutes"] = response_minutes
            item["updated_at"] = current_timestamp()
        self._audit("mark_read", message_id, {"response_minutes": response_minutes})
        return item

    def get_messages_by_sender(self, sender_id: str) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if i.get("sender_id") == sender_id]

    def get_unread_messages(self) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if not i.get("read_at")]

    def get_escalated_messages(self) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if i.get("escalated")]

    def calculate_avg_response_time(self) -> float:
        items = self.list_unbound()
        times = [i["response_time_minutes"] for i in items if isinstance(i.get("response_time_minutes"), (int, float))]
        if not times:
            return 0.0
        return sum(times) / len(times)
