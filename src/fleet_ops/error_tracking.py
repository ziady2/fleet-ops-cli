"""Error tracking with traceback redaction."""

import traceback
from typing import Any

from .utils import current_timestamp, generate_id


class ErrorTracker:
    """Tracks and stores errors with redacted tracebacks."""

    def __init__(self, storage: Any) -> None:
        self.storage = storage

    def _redact_traceback(self, tb_str: str) -> str:
        """Redact traceback to show file paths only, no variable values."""
        redacted_lines = []
        for line in tb_str.splitlines():
            stripped = line.strip()
            if stripped.startswith("File "):
                parts = stripped.split(",")
                file_part = parts[0] if parts else stripped
                line_part = parts[1].strip() if len(parts) > 1 else ""
                redacted_lines.append(f"  {file_part}, {line_part}")
            elif stripped.startswith("Traceback") or stripped == "":
                redacted_lines.append(line)
            else:
                if "Error" in stripped or "Exception" in stripped:
                    exc_type = stripped.split(":")[0]
                    redacted_lines.append(f"  {exc_type}: <redacted>")
                else:
                    redacted_lines.append("  <redacted>")
        return "\n".join(redacted_lines)

    def track(self, error: Exception, context: str = "") -> dict:
        """Record an error with a redacted traceback."""
        tb_str = traceback.format_exception(
            type(error), error, error.__traceback__
        )
        raw_tb = "".join(tb_str)
        redacted = self._redact_traceback(raw_tb)
        entry = {
            "id": generate_id(),
            "timestamp": current_timestamp(),
            "error_type": type(error).__name__,
            "context": context,
            "redacted_traceback": redacted,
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

