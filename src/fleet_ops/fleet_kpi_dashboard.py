"""Fleet KPI dashboard and performance tracking."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetKpiDashboardManager(BaseManager):
    """Fleet KPI dashboard and performance metrics."""

    COLLECTION_NAME = "fleet_kpi_dashboard"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"kpi_name", "category", "measurement_period"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("kpi_name", "")) > 200:
            raise ValidationError("kpi_name too long (max 200)")
        if len(data.get("category", "")) > 100:
            raise ValidationError("category too long (max 100)")
        if len(data.get("measurement_period", "")) > 50:
            raise ValidationError("measurement_period too long (max 50)")

    def _allowed_fields(self) -> set:
        return {
            "actual_value",
            "category",
            "data_source",
            "direction",
            "kpi_name",
            "measurement_period",
            "notes",
            "owner",
            "tags",
            "target_value",
            "threshold_amber",
            "threshold_red",
            "trend",
            "unit",
            "weight",
        }

    def kpi_scorecard(self) -> dict:
        """Generate fleet KPI scorecard."""
        items = self.list_unbound()
        green_count = 0
        amber_count = 0
        red_count = 0
        kpi_results: list[dict] = []
        for item in items:
            actual = float(item.get("actual_value", 0))
            target = float(item.get("target_value", 0))
            amber = float(item.get("threshold_amber", 0))
            direction = item.get("direction", "higher_is_better")
            if direction == "higher_is_better":
                if actual >= target:
                    color = "green"
                    green_count += 1
                elif actual >= amber:
                    color = "amber"
                    amber_count += 1
                else:
                    color = "red"
                    red_count += 1
            else:
                if actual <= target:
                    color = "green"
                    green_count += 1
                elif actual <= amber:
                    color = "amber"
                    amber_count += 1
                else:
                    color = "red"
                    red_count += 1
            kpi_results.append(
                {
                    "kpi_name": item.get("kpi_name", ""),
                    "category": item.get("category", ""),
                    "actual": actual,
                    "target": target,
                    "unit": item.get("unit", ""),
                    "color": color,
                    "trend": item.get("trend", "stable"),
                }
            )
        total = len(items)
        return {
            "total_kpis": total,
            "green": green_count,
            "amber": amber_count,
            "red": red_count,
            "health_pct": (round(green_count / total * 100, 1) if total > 0 else 0.0),
            "kpis": kpi_results,
        }

    def category_performance(self) -> dict:
        """Analyze KPI performance by category."""
        items = self.list_unbound()
        by_category: dict[str, dict] = {}
        for item in items:
            cat = item.get("category", "other")
            actual = float(item.get("actual_value", 0))
            target = float(item.get("target_value", 0))
            weight = float(item.get("weight", 1))
            if cat not in by_category:
                by_category[cat] = {
                    "count": 0,
                    "on_target": 0,
                    "weighted_score": 0.0,
                    "total_weight": 0.0,
                }
            by_category[cat]["count"] += 1
            by_category[cat]["total_weight"] += weight
            achievement = min(actual / target, 1.0) * 100 if target > 0 else 0.0
            by_category[cat]["weighted_score"] += achievement * weight
            if actual >= target:
                by_category[cat]["on_target"] += 1
        result: list[dict] = []
        for cat, data in by_category.items():
            weighted_avg = round(data["weighted_score"] / data["total_weight"], 1) if data["total_weight"] > 0 else 0.0
            result.append(
                {
                    "category": cat,
                    "kpi_count": data["count"],
                    "on_target": data["on_target"],
                    "weighted_score": weighted_avg,
                }
            )
        result.sort(key=lambda x: x["weighted_score"], reverse=True)
        return {"categories": result}

    def trend_analysis(self) -> dict:
        """Analyze KPI trends across the fleet."""
        items = self.list_unbound()
        improving = 0
        declining = 0
        stable = 0
        trend_data: list[dict] = []
        for item in items:
            trend = item.get("trend", "stable")
            if trend == "improving":
                improving += 1
            elif trend == "declining":
                declining += 1
            else:
                stable += 1
            trend_data.append(
                {
                    "kpi_name": item.get("kpi_name", ""),
                    "trend": trend,
                    "actual": float(item.get("actual_value", 0)),
                    "target": float(item.get("target_value", 0)),
                }
            )
        return {
            "improving": improving,
            "declining": declining,
            "stable": stable,
            "trend_details": trend_data,
        }

    def owner_accountability(self) -> dict:
        """Track KPI performance by owner."""
        items = self.list_unbound()
        by_owner: dict[str, dict] = {}
        for item in items:
            owner = item.get("owner", "unassigned")
            actual = float(item.get("actual_value", 0))
            target = float(item.get("target_value", 0))
            if owner not in by_owner:
                by_owner[owner] = {
                    "total": 0,
                    "on_target": 0,
                }
            by_owner[owner]["total"] += 1
            if actual >= target:
                by_owner[owner]["on_target"] += 1
        result: list[dict] = []
        for owner, data in by_owner.items():
            result.append(
                {
                    "owner": owner,
                    "total_kpis": data["total"],
                    "on_target": data["on_target"],
                    "achievement_pct": round(data["on_target"] / data["total"] * 100, 1),
                }
            )
        result.sort(key=lambda x: x["achievement_pct"], reverse=True)
        return {"owners": result}

    def update_actual(self, kpi_id: str, actual_value: float) -> dict:
        """Update a KPI actual value."""
        with self._guarded_write("update_actual", kpi_id) as items:
            item = next((i for i in items if i["id"] == kpi_id), None)
            if not item:
                raise NotFoundError(f"KPI {kpi_id} not found")
            item["actual_value"] = actual_value
            item["updated_at"] = current_timestamp()
        self._audit(
            "update_actual",
            kpi_id,
            {"actual_value": actual_value},
        )
        return item
