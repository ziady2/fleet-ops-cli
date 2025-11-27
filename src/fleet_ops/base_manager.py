"""Base manager providing CRUD, audit, rate limiting, and access control."""

import logging
import os
import threading
import time
from contextlib import contextmanager
from typing import Any, ClassVar, Generator

from .constants import MIN_OFFSET
from .exceptions import AuthenticationError, NotFoundError, RateLimitError, ValidationError


class BaseManager:
    """Base class for all domain managers."""

    COLLECTION_NAME: str | None = None
    PROTECTED_FIELDS: set[str] = {"id", "created_at", "updated_at", "role", "status", "type"}
    _rate_limit_lock: ClassVar[threading.Lock] = threading.Lock()
    _rate_limit_timestamps: ClassVar[dict[str, list[float]]] = {}

    def __init__(self, storage: Any, config: dict | None = None) -> None:
        self.storage = storage
        self.config = config or {}
        self.logger = logging.getLogger(self.__class__.__name__)
        self._init_infrastructure()

    def _init_infrastructure(self) -> None:
        from .error_tracking import ErrorTracker
        from .health import HealthChecker
        from .metrics import MetricsCollector, MetricsRegistry

        self.metrics = MetricsCollector()
        self.error_tracker = ErrorTracker(self.storage)
        self.health_checker = HealthChecker(self.storage)
        registry = MetricsRegistry()
        registry.register(type(self).__name__, self.metrics)

    def _collection_name(self) -> str:
        if not self.COLLECTION_NAME:
            raise ValueError(f"{type(self).__name__} must set COLLECTION_NAME")
        return self.COLLECTION_NAME

    def _check_access(self, operation: str) -> None:
        secret = self.config.get("secret_key", "") or os.environ.get("SECRET_KEY", "")
        api_key = self.config.get("api_key", "") or os.environ.get("API_KEY", "")
        if not secret:
            raise AuthenticationError("SECRET_KEY not configured")
        if not api_key:
            raise AuthenticationError("API_KEY not configured")

    def _check_rate_limit(self) -> None:
        cls_name = type(self).__name__
        with BaseManager._rate_limit_lock:
            now = time.time()
            window = self.config.get("rate_limit_window", 60)
            max_requests = self.config.get("rate_limit_max", 100)
            timestamps = BaseManager._rate_limit_timestamps.get(cls_name, [])
            timestamps = [t for t in timestamps if now - t < window]
            if len(timestamps) >= max_requests:
                BaseManager._rate_limit_timestamps[cls_name] = timestamps
                raise RateLimitError("Rate limit exceeded")
            timestamps.append(now)
            BaseManager._rate_limit_timestamps[cls_name] = timestamps

    @contextmanager
    def _guarded_write(self, action: str, item_id: str = "") -> Generator[list, None, None]:
        self._check_access("write")
        self._check_rate_limit()
        self.logger.info("Write operation: %s on %s", action, self._collection_name())
        self.metrics.increment(f"{self._collection_name()}.{action}")
        items = self.storage.load(self._collection_name())  # type: ignore[union-attr]
        try:
            yield items
            self.storage.save(self._collection_name(), items)  # type: ignore[union-attr]
            self.logger.debug("Write completed: %s", action)
        except Exception as exc:
            self.error_tracker.track(exc)
            self.logger.error("Write failed: %s — %s", action, type(exc).__name__)
            raise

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
            return None
        entry = self._build_audit_entry(action, item_id, details)
        audits = self.storage.load("audit_log")  # type: ignore[union-attr]
        audits.append(entry)
        self.storage.save("audit_log", audits)  # type: ignore[union-attr]
        return None

    def list_unbound(self, **kwargs: object) -> list[dict]:
        self._check_access("read")
        self.logger.debug("Query: list_unbound on %s", self._collection_name())
        self.metrics.increment(f"{self._collection_name()}.list")
        return self.storage.load(self._collection_name())  # type: ignore[union-attr]

    def get(self, item_id: str) -> dict | None:
        self._check_access("read")
        self.metrics.increment(f"{self._collection_name()}.get")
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
        rejected = set(data.keys()) & self.PROTECTED_FIELDS
        if rejected:
            raise ValidationError(f"Cannot update protected fields: {rejected}")
        unknown = set(data.keys()) - self._allowed_fields()
        if unknown:
            raise ValidationError(f"Unknown fields: {unknown}")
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

    def archive(self, item_id: str, reason: str = "") -> dict:
        """Archive a record by ID."""
        from .utils import current_timestamp

        if reason and len(reason) > 500:
            raise ValidationError("reason too long (max 500)")
        with self._guarded_write("archive", item_id) as items:
            item = next((i for i in items if i["id"] == item_id), None)
            if not item:
                raise NotFoundError(f"Item {item_id} not found")
            if item.get("archived"):
                raise ValidationError("Item already archived")
            item["archived"] = True
            item["archived_at"] = current_timestamp()
            if reason:
                item["archive_reason"] = reason
            item["updated_at"] = current_timestamp()
        self._audit("archive", item_id, {"reason": reason})
        return item

    def restore(self, item_id: str) -> dict:
        """Restore an archived record."""
        from .utils import current_timestamp

        with self._guarded_write("restore", item_id) as items:
            item = next((i for i in items if i["id"] == item_id), None)
            if not item:
                raise NotFoundError(f"Item {item_id} not found")
            if not item.get("archived"):
                raise ValidationError("Item is not archived")
            item["archived"] = False
            item.pop("archived_at", None)
            item.pop("archive_reason", None)
            item["updated_at"] = current_timestamp()
        self._audit("restore", item_id, {})
        return item

    def add_tag(self, item_id: str, tag: str) -> dict:
        """Add a tag to a record."""
        if len(tag) > 100:
            raise ValidationError("tag too long (max 100)")
        from .utils import current_timestamp

        with self._guarded_write("add_tag", item_id) as items:
            item = next((i for i in items if i["id"] == item_id), None)
            if not item:
                raise NotFoundError(f"Item {item_id} not found")
            tags = item.get("tags", [])
            if tag not in tags:
                tags.append(tag)
                item["tags"] = tags
            item["updated_at"] = current_timestamp()
        self._audit("add_tag", item_id, {"tag": tag})
        return item

    def remove_tag(self, item_id: str, tag: str) -> dict:
        """Remove a tag from a record."""
        from .utils import current_timestamp

        with self._guarded_write("remove_tag", item_id) as items:
            item = next((i for i in items if i["id"] == item_id), None)
            if not item:
                raise NotFoundError(f"Item {item_id} not found")
            tags = item.get("tags", [])
            if tag in tags:
                tags.remove(tag)
                item["tags"] = tags
            item["updated_at"] = current_timestamp()
        self._audit("remove_tag", item_id, {"tag": tag})
        return item

    def search_records(self, query: str, fields: list[str] | None = None) -> list[dict]:
        """Search records by text match across specified fields."""
        if len(query) > 500:
            raise ValidationError("query too long (max 500)")
        items = self.list_unbound()
        search_fields = fields or ["name", "title", "description", "notes"]
        query_lower = query.lower()
        return [item for item in items if any(query_lower in str(item.get(f, "")).lower() for f in search_fields)]

    def get_by_tag(self, tag: str) -> list[dict]:
        """Get all records with a specific tag."""
        items = self.list_unbound()
        return [item for item in items if tag in item.get("tags", [])]

    def count(self) -> int:
        """Return the total count of records."""
        return len(self.list_unbound())

    def _validate_data(self, data: dict) -> None:
        """Subclass hook for domain-specific validation."""

    def _allowed_fields(self) -> set[str]:
        """Subclass hook: return set of fields allowed in update()."""
        return set()
