"""Base manager providing CRUD, audit, rate limiting, and access control."""

import threading
import time
from contextlib import contextmanager
from typing import Any, Generator

from .constants import MIN_OFFSET
from .exceptions import AuthenticationError, RateLimitError


class BaseManager:
    """Base class for all domain managers."""

    COLLECTION_NAME: str | None = None

    def __init__(self, storage: Any, config: dict | None = None) -> None:
        self.storage = storage
        self.config = config or {}
        self._rate_limit_lock = threading.Lock()
        self._rate_limit_timestamps: list[float] = []

    def _collection_name(self) -> str:
        if not self.COLLECTION_NAME:
            raise ValueError(f"{type(self).__name__} must set COLLECTION_NAME")
        return self.COLLECTION_NAME

    def _check_access(self, operation: str) -> None:
        secret = self.config.get("secret_key", "")
        api_key = self.config.get("api_key", "")
        if not secret or not api_key:
            raise AuthenticationError("Missing credentials")

    def _check_rate_limit(self) -> None:
        with self._rate_limit_lock:
            now = time.time()
            window = self.config.get("rate_limit_window", 60)
            max_requests = self.config.get("rate_limit_max", 100)
            self._rate_limit_timestamps = [t for t in self._rate_limit_timestamps if now - t < window]
            if len(self._rate_limit_timestamps) >= max_requests:
                raise RateLimitError("Rate limit exceeded")
            self._rate_limit_timestamps.append(now)

    @contextmanager
    def _guarded_write(self, action: str, item_id: str = "") -> Generator[list, None, None]:
        self._check_access("write")
        self._check_rate_limit()
        items = self.storage.load(self._collection_name())  # type: ignore[union-attr]
        yield items
        self.storage.save(self._collection_name(), items)  # type: ignore[union-attr]

    def _build_audit_entry(self, action: str, item_id: str, details: dict) -> dict:
        from .utils import current_timestamp, generate_id

        return {
            "id": generate_id(),
            "timestamp": current_timestamp(),
            "action": action,
            "item_id": item_id,
            "details": details,
        }

    def _audit(self, action: str, item_id: str, details: dict) -> None:
        if not self.config.get("enable_audit", True):
            return
        entry = self._build_audit_entry(action, item_id, details)
        audits = self.storage.load("audit_log")  # type: ignore[union-attr]
        audits.append(entry)
        self.storage.save("audit_log", audits)  # type: ignore[union-attr]

    def list_unbound(self, **kwargs: object) -> list[dict]:
        self._check_access("read")
        return self.storage.load(self._collection_name())  # type: ignore[union-attr]

    def get(self, item_id: str) -> dict | None:
        self._check_access("read")
        items = self.storage.load(self._collection_name())  # type: ignore[union-attr]
        return next((i for i in items if i["id"] == item_id), None)

    def create(self, data: dict) -> dict:
        from .utils import current_timestamp, generate_id

        self._validate_data(data)
        item = {
            "id": generate_id(),
            "created_at": current_timestamp(),
            "updated_at": current_timestamp(),
            **data,
        }
        with self._guarded_write("create", item["id"]) as items:
            items.append(item)
        self._audit("create", item["id"], {"fields": list(data.keys())})
        return item

    def update(self, item_id: str, data: dict) -> dict:
        PROTECTED = {"id", "created_at", "status", "role", "type"}
        bad = PROTECTED & set(data.keys())
        if bad:
            raise ValueError(f"Cannot update protected fields: {bad}")
        unknown = set(data.keys()) - self._allowed_fields()
        if unknown:
            raise ValueError(f"Unknown fields: {unknown}")
        from .utils import current_timestamp

        with self._guarded_write("update", item_id) as items:
            item = next((i for i in items if i["id"] == item_id), None)
            if not item:
                raise KeyError(f"Item {item_id} not found")
            item.update(data)
            item["updated_at"] = current_timestamp()
        self._audit("update", item_id, {"updated_fields": list(data.keys())})
        return item

    def delete(self, item_id: str) -> bool:
        with self._guarded_write("delete", item_id) as items:
            before = len(items)
            items[:] = [i for i in items if i["id"] != item_id]
            if len(items) == before:
                raise KeyError(f"Item {item_id} not found")
        self._audit("delete", item_id, {})
        return True

    def list_items(self, offset: int = 0, limit: int = 50) -> list[dict]:
        items = self.list_unbound()
        offset = max(MIN_OFFSET, offset)
        return items[offset : offset + limit]

    def _validate_data(self, data: dict) -> None:
        """Subclass hook for domain-specific validation."""

    def _allowed_fields(self) -> set[str]:
        """Subclass hook: return set of fields allowed in update()."""
        return set()
