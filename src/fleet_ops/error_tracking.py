"""Error tracking with traceback redaction."""

import traceback
from typing import Any

from .utils import current_timestamp, generate_id


class ErrorTracker:
    """Tracks and stores errors with redacted tracebacks."""

    def __init__(self, storage: Any) -> None:
        self.storage = storage

    def _redact_traceback(self, tb: Any) -> list[str]:
        """Redact traceback to file paths and line numbers only — no variable values."""
        if tb is None:
            return []
        frames = traceback.extract_tb(tb)
        return [f"{f.filename}:{f.lineno} in {f.name}" for f in frames]

    def track(self, error: Exception, context: str = "") -> dict:
        """Record an error with a redacted traceback. Stores only error type, never str(error)."""
        redacted = self._redact_traceback(error.__traceback__)
        entry = {
            "id": generate_id(),
            "timestamp": current_timestamp(),
            "error_type": type(error).__name__,
            "message": type(error).__name__,
            "context": context,
            "traceback_summary": redacted,
        }
        errors = self.storage.load("error_log")  # type: ignore[union-attr]
        errors.append(entry)
        self.storage.save("error_log", errors)  # type: ignore[union-attr]
        return entry

    def get_recent(self, limit: int = 20) -> list[dict]:
        """Return the most recent tracked errors."""
        errors = self.storage.load("error_log")  # type: ignore[union-attr]
        return errors[-limit:]

    def get_by_type(self, error_type: str) -> list[dict]:
        """Return all tracked errors of a given type."""
        errors = self.storage.load("error_log")  # type: ignore[union-attr]
        return [e for e in errors if e.get("error_type") == error_type]

    def clear(self) -> int:
        """Clear all tracked errors, returning the count removed."""
        errors = self.storage.load("error_log")  # type: ignore[union-attr]
        count = len(errors)
        self.storage.save("error_log", [])  # type: ignore[union-attr]
        return count

    def summary(self) -> dict:
        """Return a summary of tracked errors by type."""
        errors = self.storage.load("error_log")  # type: ignore[union-attr]
        by_type: dict[str, int] = {}
        for err in errors:
            t = err.get("error_type", "unknown")
            by_type[t] = by_type.get(t, 0) + 1
        return {
            "total": len(errors),
            "by_type": by_type,
        }
