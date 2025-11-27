"""Metrics collection for fleet operations."""

import threading
import time
from typing import ClassVar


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

    def get_metrics(self) -> dict:
        """Return all metrics for registry aggregation."""
        return self.snapshot()


class MetricsRegistry:
    """Singleton registry that aggregates metrics from all managers."""

    _instance: ClassVar["MetricsRegistry | None"] = None
    _lock: ClassVar[threading.Lock] = threading.Lock()

    def __init__(self) -> None:
        if not hasattr(self, "_collectors"):
            self._collectors: dict[str, MetricsCollector] = {}

    def __new__(cls) -> "MetricsRegistry":
        with cls._lock:
            if cls._instance is None:
                cls._instance = super().__new__(cls)
            return cls._instance

    def register(self, name: str, collector: MetricsCollector) -> None:
        """Register a named metrics collector."""
        self._collectors[name] = collector

    def unregister(self, name: str) -> None:
        """Remove a named metrics collector."""
        self._collectors.pop(name, None)

    def get_collector(self, name: str) -> MetricsCollector | None:
        """Get a specific collector by name."""
        return self._collectors.get(name)

    def get_all_metrics(self) -> dict[str, dict]:
        """Aggregate metrics from all registered collectors."""
        return {name: c.get_metrics() for name, c in self._collectors.items()}

    def get_all_counters(self) -> dict[str, dict[str, int]]:
        """Get counters from all registered collectors."""
        result: dict[str, dict[str, int]] = {}
        for name, collector in self._collectors.items():
            snapshot = collector.snapshot()
            if snapshot["counters"]:
                result[name] = snapshot["counters"]
        return result

    def registered_names(self) -> list[str]:
        """List all registered collector names."""
        return list(self._collectors.keys())

    @classmethod
    def reset_instance(cls) -> None:
        """Reset the singleton (for testing)."""
        with cls._lock:
            cls._instance = None
