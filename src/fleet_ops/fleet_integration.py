"""Fleet system integration management."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetIntegrationManager(BaseManager):
    """Fleet system integration and API management."""

    COLLECTION_NAME = "fleet_integrations"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"integration_name", "system_type", "endpoint_url"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("integration_name", "")) > 200:
            raise ValidationError("integration_name too long (max 200)")
        if len(data.get("system_type", "")) > 100:
            raise ValidationError("system_type too long (max 100)")
        if len(data.get("endpoint_url", "")) > 500:
            raise ValidationError("endpoint_url too long (max 500)")

    def _allowed_fields(self) -> set:
        return {
            "api_version",
            "auth_method",
            "data_format",
            "direction",
            "enabled",
            "endpoint_url",
            "error_count",
            "integration_name",
            "last_error",
            "last_sync_at",
            "notes",
            "protocol",
            "rate_limit_per_min",
            "request_count",
            "response_time_avg_ms",
            "retry_policy",
            "success_count",
            "sync_frequency_minutes",
            "sync_interval",
            "system_type",
            "tags",
            "timeout_seconds",
        }

    def integration_health(self) -> dict:
        """Check health of all integrations."""
        items = self.list_unbound()
        healthy = 0
        degraded = 0
        down = 0
        by_system: dict[str, dict] = {}
        for item in items:
            enabled = item.get("enabled", True)
            errors = int(item.get("error_count", 0))
            requests = int(item.get("request_count", 0))
            success = int(item.get("success_count", 0))
            stype = item.get("system_type", "unknown")
            if not enabled:
                down += 1
            elif requests > 0:
                rate = success / requests * 100
                if rate >= 99:
                    healthy += 1
                elif rate >= 90:
                    degraded += 1
                else:
                    down += 1
            else:
                healthy += 1
            if stype not in by_system:
                by_system[stype] = {
                    "count": 0,
                    "errors": 0,
                    "requests": 0,
                }
            by_system[stype]["count"] += 1
            by_system[stype]["errors"] += errors
            by_system[stype]["requests"] += requests
        return {
            "total_integrations": len(items),
            "healthy": healthy,
            "degraded": degraded,
            "down": down,
            "health_pct": (round(healthy / len(items) * 100, 1) if items else 0.0),
            "by_system_type": by_system,
        }

    def sync_performance(self) -> dict:
        """Analyze synchronization performance metrics."""
        items = self.list_unbound()
        response_times: list[float] = []
        total_requests = 0
        total_success = 0
        total_errors = 0
        by_direction: dict[str, dict] = {}
        for item in items:
            avg_ms = float(item.get("response_time_avg_ms", 0))
            requests = int(item.get("request_count", 0))
            success = int(item.get("success_count", 0))
            errors = int(item.get("error_count", 0))
            direction = item.get("direction", "bidirectional")
            if avg_ms > 0:
                response_times.append(avg_ms)
            total_requests += requests
            total_success += success
            total_errors += errors
            if direction not in by_direction:
                by_direction[direction] = {
                    "requests": 0,
                    "success": 0,
                    "avg_response_ms": [],
                }
            by_direction[direction]["requests"] += requests
            by_direction[direction]["success"] += success
            if avg_ms > 0:
                by_direction[direction]["avg_response_ms"].append(avg_ms)
        dir_summary: dict[str, dict] = {}
        for d, data in by_direction.items():
            times = data["avg_response_ms"]
            dir_summary[d] = {
                "requests": data["requests"],
                "success_rate": (
                    round(
                        data["success"] / data["requests"] * 100,
                        1,
                    )
                    if data["requests"] > 0
                    else 0.0
                ),
                "avg_response_ms": (round(sum(times) / len(times), 1) if times else 0.0),
            }
        avg_response = (
            round(
                sum(response_times) / len(response_times),
                1,
            )
            if response_times
            else 0.0
        )
        return {
            "total_requests": total_requests,
            "total_success": total_success,
            "total_errors": total_errors,
            "success_rate": (round(total_success / total_requests * 100, 1) if total_requests > 0 else 0.0),
            "avg_response_ms": avg_response,
            "by_direction": dir_summary,
        }

    def error_analysis(self) -> dict:
        """Analyze integration errors and failure patterns."""
        items = self.list_unbound()
        error_integrations: list[dict] = []
        total_errors = 0
        for item in items:
            errors = int(item.get("error_count", 0))
            requests = int(item.get("request_count", 0))
            last_err = item.get("last_error", "")
            total_errors += errors
            if errors > 0:
                error_rate = round(errors / requests * 100, 1) if requests > 0 else 0.0
                error_integrations.append(
                    {
                        "integration": item.get("integration_name", ""),
                        "system_type": item.get("system_type", ""),
                        "error_count": errors,
                        "error_rate": error_rate,
                        "last_error": last_err[:200],
                    }
                )
        error_integrations.sort(key=lambda x: x["error_count"], reverse=True)
        return {
            "total_errors": total_errors,
            "integrations_with_errors": len(error_integrations),
            "top_error_sources": error_integrations[:10],
        }

    def api_usage_report(self) -> dict:
        """Generate API usage report across integrations."""
        items = self.list_unbound()
        by_protocol: dict[str, int] = {}
        by_format: dict[str, int] = {}
        by_auth: dict[str, int] = {}
        rate_limited = 0
        for item in items:
            protocol = item.get("protocol", "rest")
            fmt = item.get("data_format", "json")
            auth = item.get("auth_method", "none")
            limit = int(item.get("rate_limit_per_min", 0))
            by_protocol[protocol] = by_protocol.get(protocol, 0) + 1
            by_format[fmt] = by_format.get(fmt, 0) + 1
            by_auth[auth] = by_auth.get(auth, 0) + 1
            if limit > 0:
                rate_limited += 1
        return {
            "total_integrations": len(items),
            "by_protocol": by_protocol,
            "by_data_format": by_format,
            "by_auth_method": by_auth,
            "rate_limited_count": rate_limited,
        }

    def toggle_integration(self, integration_id: str, enabled: bool) -> dict:
        """Enable or disable an integration."""
        with self._guarded_write("toggle_integration", integration_id) as items:
            item = next(
                (i for i in items if i["id"] == integration_id),
                None,
            )
            if not item:
                raise NotFoundError(f"Integration {integration_id} not found")
            item["enabled"] = enabled
            item["updated_at"] = current_timestamp()
        self._audit(
            "toggle_integration",
            integration_id,
            {"enabled": enabled},
        )
        return item
