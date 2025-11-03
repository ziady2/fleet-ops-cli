"""Fleet communication and dispatch messaging management."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetCommunicationsManager(BaseManager):
    """Fleet communication and dispatch messaging management."""

    COLLECTION_NAME = "fleet_communications"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"message_type", "recipient_id", "sender_id"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("sender_id", "")) > 100:
            raise ValidationError("sender_id too long (max 100)")
        if len(data.get("recipient_id", "")) > 100:
            raise ValidationError("recipient_id too long (max 100)")
        if len(data.get("subject", "")) > 500:
            raise ValidationError("subject too long (max 500)")
        if len(data.get("body", "")) > 5000:
            raise ValidationError("body too long (max 5000)")

    def _allowed_fields(self) -> set:
        return {
            "acknowledged",
            "attachment_count",
            "auto_generated",
            "body",
            "broadcast",
            "channel",
            "delivery_confirmed",
            "geofence_trigger",
            "message_type",
            "notes",
            "priority",
            "read",
            "recipient_id",
            "response_time_seconds",
            "sender_id",
            "subject",
            "tags",
            "thread_id",
        }

    def response_time_analysis(self) -> dict:
        """Analyze message response times across priority and channel."""
        items = self.list_unbound()
        response_times: list[float] = []
        by_priority: dict[str, list[float]] = {}
        by_channel: dict[str, list[float]] = {}
        for item in items:
            rt = float(item.get("response_time_seconds", 0))
            if rt > 0:
                response_times.append(rt)
                priority = item.get("priority", "normal")
                channel = item.get("channel", "unknown")
                if priority not in by_priority:
                    by_priority[priority] = []
                by_priority[priority].append(rt)
                if channel not in by_channel:
                    by_channel[channel] = []
                by_channel[channel].append(rt)
        avg_rt = round(sum(response_times) / len(response_times), 1) if response_times else 0.0
        response_times.sort()
        median_rt = response_times[len(response_times) // 2] if response_times else 0.0
        p95_idx = int(len(response_times) * 0.95)
        p95_rt = response_times[min(p95_idx, len(response_times) - 1)] if response_times else 0.0
        priority_avgs = {k: round(sum(v) / len(v), 1) for k, v in by_priority.items()}
        channel_avgs = {k: round(sum(v) / len(v), 1) for k, v in by_channel.items()}
        return {
            "total_with_response": len(response_times),
            "avg_response_seconds": avg_rt,
            "median_response_seconds": median_rt,
            "p95_response_seconds": p95_rt,
            "by_priority": priority_avgs,
            "by_channel": channel_avgs,
        }

    def message_volume_report(self) -> dict:
        """Generate message volume breakdown report."""
        items = self.list_unbound()
        by_type: dict[str, int] = {}
        by_channel: dict[str, int] = {}
        broadcast_count = 0
        auto_count = 0
        read_count = 0
        acknowledged_count = 0
        for item in items:
            mtype = item.get("message_type", "unknown")
            channel = item.get("channel", "unknown")
            by_type[mtype] = by_type.get(mtype, 0) + 1
            by_channel[channel] = by_channel.get(channel, 0) + 1
            if item.get("broadcast"):
                broadcast_count += 1
            if item.get("auto_generated"):
                auto_count += 1
            if item.get("read"):
                read_count += 1
            if item.get("acknowledged"):
                acknowledged_count += 1
        total = len(items)
        return {
            "total_messages": total,
            "by_type": by_type,
            "by_channel": by_channel,
            "broadcast_count": broadcast_count,
            "auto_generated_count": auto_count,
            "read_rate": (round(read_count / total * 100, 1) if total > 0 else 0.0),
            "acknowledgment_rate": (round(acknowledged_count / total * 100, 1) if total > 0 else 0.0),
        }

    def driver_comm_scorecard(self) -> dict:
        """Score each driver on communication responsiveness."""
        items = self.list_unbound()
        drivers: dict[str, dict] = {}
        for item in items:
            did = item.get("recipient_id", "")
            if did not in drivers:
                drivers[did] = {
                    "received": 0,
                    "read": 0,
                    "acknowledged": 0,
                    "response_times": [],
                }
            drivers[did]["received"] += 1
            if item.get("read"):
                drivers[did]["read"] += 1
            if item.get("acknowledged"):
                drivers[did]["acknowledged"] += 1
            rt = float(item.get("response_time_seconds", 0))
            if rt > 0:
                drivers[did]["response_times"].append(rt)
        scorecards: list[dict] = []
        for did, data in drivers.items():
            rts = data["response_times"]
            avg_rt = round(sum(rts) / len(rts), 1) if rts else 0.0
            read_rate = round(data["read"] / data["received"] * 100, 1) if data["received"] > 0 else 0.0
            ack_rate = (
                round(
                    data["acknowledged"] / data["received"] * 100,
                    1,
                )
                if data["received"] > 0
                else 0.0
            )
            score = round(
                read_rate * 0.3 + ack_rate * 0.4 + max(0, 100 - avg_rt / 60) * 0.3,
                1,
            )
            scorecards.append(
                {
                    "driver_id": did,
                    "messages_received": data["received"],
                    "read_rate": read_rate,
                    "ack_rate": ack_rate,
                    "avg_response_seconds": avg_rt,
                    "comm_score": score,
                }
            )
        scorecards.sort(key=lambda x: x["comm_score"], reverse=True)
        return {"drivers": scorecards}

    def broadcast_effectiveness(self) -> dict:
        """Analyze effectiveness of broadcast messages."""
        items = self.list_unbound()
        broadcasts = [i for i in items if i.get("broadcast")]
        if not broadcasts:
            return {
                "total_broadcasts": 0,
                "avg_read_rate": 0.0,
            }
        total_read = sum(1 for b in broadcasts if b.get("read"))
        total_ack = sum(1 for b in broadcasts if b.get("acknowledged"))
        by_type: dict[str, dict] = {}
        for b in broadcasts:
            mtype = b.get("message_type", "unknown")
            if mtype not in by_type:
                by_type[mtype] = {"sent": 0, "read": 0}
            by_type[mtype]["sent"] += 1
            if b.get("read"):
                by_type[mtype]["read"] += 1
        for data in by_type.values():
            data["read_rate"] = round(data["read"] / data["sent"] * 100, 1) if data["sent"] > 0 else 0.0
        return {
            "total_broadcasts": len(broadcasts),
            "read_rate": round(total_read / len(broadcasts) * 100, 1),
            "ack_rate": round(total_ack / len(broadcasts) * 100, 1),
            "by_type": by_type,
        }

    def acknowledge_message(self, message_id: str) -> dict:
        """Mark a message as acknowledged."""
        with self._guarded_write("acknowledge_message", message_id) as items:
            item = next(
                (i for i in items if i["id"] == message_id),
                None,
            )
            if not item:
                raise NotFoundError(f"Message {message_id} not found")
            item["acknowledged"] = True
            item["read"] = True
            item["updated_at"] = current_timestamp()
        self._audit("acknowledge_message", message_id, {})
        return item
