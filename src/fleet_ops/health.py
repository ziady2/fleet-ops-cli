"""Health check module — READ-ONLY operations only."""

from typing import Any

from .constants import (
    HEALTH_STATUS_DEGRADED,
    HEALTH_STATUS_OK,
    HEALTH_STATUS_UNHEALTHY,
)


class HealthChecker:
    """Performs read-only health checks on the system."""

    def __init__(self, storage: Any) -> None:
        self.storage = storage

    def _check_storage(self) -> dict:
        """Check storage health by performing a read-only operation."""
        try:
            self.storage.load("_health_check")  # type: ignore[union-attr]
            return {"component": "storage", "status": HEALTH_STATUS_OK}
        except Exception as exc:
            return {
                "component": "storage",
                "status": HEALTH_STATUS_UNHEALTHY,
                "error": str(exc),
            }

    def _check_collections(self, collections: list[str]) -> list[dict]:
        """Verify that expected collections are readable."""
        results = []
        for name in collections:
            try:
                self.storage.load(name)  # type: ignore[union-attr]
                results.append(
                    {"collection": name, "status": HEALTH_STATUS_OK}
                )
            except Exception:
                results.append(
                    {
                        "collection": name,
                        "status": HEALTH_STATUS_DEGRADED,
                    }
                )
        return results

    def check(self, collections: list[str] | None = None) -> dict:
        """Run all health checks and return aggregated status."""
        storage_result = self._check_storage()
        collection_results: list[dict] = []
        if collections:
            collection_results = self._check_collections(collections)
        all_ok = storage_result["status"] == HEALTH_STATUS_OK and all(
            r["status"] == HEALTH_STATUS_OK for r in collection_results
        )
        any_unhealthy = storage_result[
            "status"
        ] == HEALTH_STATUS_UNHEALTHY or any(
            r["status"] == HEALTH_STATUS_UNHEALTHY for r in collection_results
        )
        if all_ok:
            overall = HEALTH_STATUS_OK
        elif any_unhealthy:
            overall = HEALTH_STATUS_UNHEALTHY
        else:
            overall = HEALTH_STATUS_DEGRADED
        return {
            "status": overall,
            "storage": storage_result,
            "collections": collection_results,
        }

