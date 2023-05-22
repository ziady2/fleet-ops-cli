"""Metrics collection for fleet operations."""

import threading
import time


class MetricsCollector:
    """Collects counters, timers, and gauges for monitoring."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._counters: dict[str, int] = {}
        self._timers: dict[str, list[float]] = {}
        self._gauges: dict[str, float] = {}

    def increment(self, name: str, amount: int = 1) -> None:
        """Increment a counter by the given amount."""
        with self._lock:
            self._counters[name] = self._counters.get(name, 0) + amount

    def get_counter(self, name: str) -> int:
        """Get the current value of a counter."""
        with self._lock:
            return self._counters.get(name, 0)

    def record_time(self, name: str, duration: float) -> None:
        """Record a timing measurement."""
        with self._lock:
            if name not in self._timers:
                self._timers[name] = []
            self._timers[name].append(duration)

    def get_timer_stats(self, name: str) -> dict:
        """Get statistics for a timer."""
        with self._lock:
            values = self._timers.get(name, [])
            if not values:
                return {"count": 0, "min": 0, "max": 0, "avg": 0}
            return {
                "count": len(values),
                "min": min(values),
                "max": max(values),
                "avg": sum(values) / len(values),
            }

    def set_gauge(self, name: str, value: float) -> None:
        """Set a gauge to a specific value."""
        with self._lock:
            self._gauges[name] = value

    def get_gauge(self, name: str) -> float:
        """Get the current value of a gauge."""
        with self._lock:
            return self._gauges.get(name, 0.0)

    def start_timer(self) -> float:
        """Return the current time for use as a timer start."""
        return time.monotonic()

    def stop_timer(self, name: str, start: float) -> float:
        """Stop a timer and record the elapsed duration."""
        elapsed = time.monotonic() - start
        self.record_time(name, elapsed)
        return elapsed

    def snapshot(self) -> dict:
        """Return a snapshot of all collected metrics."""
        with self._lock:
            return {
                "counters": dict(self._counters),
                "timers": {
                    k: {
                        "count": len(v),
                        "min": min(v) if v else 0,
                        "max": max(v) if v else 0,
                        "avg": sum(v) / len(v) if v else 0,
                    }
                    for k, v in self._timers.items()
                },
                "gauges": dict(self._gauges),
            }

    def reset(self) -> None:
        """Reset all collected metrics."""
        with self._lock:
            self._counters.clear()
            self._timers.clear()
            self._gauges.clear()

