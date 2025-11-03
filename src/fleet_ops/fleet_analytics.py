"""Fleet analytics and business intelligence."""

from .base_manager import BaseManager
from .exceptions import ValidationError
from .validators import sanitize_text


class FleetAnalyticsManager(BaseManager):
    """Fleet analytics and business intelligence."""

    COLLECTION_NAME = "fleet_analytics"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"metric_name", "metric_type", "period"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("metric_name", "")) > 200:
            raise ValidationError("metric_name too long (max 200)")
        if len(data.get("metric_type", "")) > 100:
            raise ValidationError("metric_type too long (max 100)")
        if len(data.get("period", "")) > 50:
            raise ValidationError("period too long (max 50)")
        if len(data.get("department", "")) > 100:
            raise ValidationError("department too long (max 100)")

    def _allowed_fields(self) -> set:
        return {
            "actual_value",
            "baseline_value",
            "category",
            "comparison_period",
            "data_source",
            "department",
            "dimension",
            "forecast_value",
            "metric_name",
            "metric_type",
            "notes",
            "period",
            "region",
            "tags",
            "target_value",
            "trend_direction",
            "unit",
            "variance_pct",
            "vehicle_id",
            "weight",
        }

    def kpi_dashboard(self) -> dict:
        """Generate KPI dashboard with current vs target metrics."""
        items = self.list_unbound()
        kpis: list[dict] = []
        total_on_target = 0
        total_metrics = 0
        for item in items:
            actual = float(item.get("actual_value", 0))
            target = float(item.get("target_value", 0))
            baseline = float(item.get("baseline_value", 0))
            if target > 0:
                total_metrics += 1
                achievement = round(actual / target * 100, 1)
                if achievement >= 95:
                    total_on_target += 1
                improvement = (
                    round(
                        (actual - baseline) / baseline * 100,
                        1,
                    )
                    if baseline > 0
                    else 0.0
                )
                kpis.append(
                    {
                        "metric": item.get("metric_name", ""),
                        "type": item.get("metric_type", ""),
                        "actual": actual,
                        "target": target,
                        "achievement_pct": achievement,
                        "improvement_vs_baseline": improvement,
                        "trend": item.get("trend_direction", "flat"),
                        "unit": item.get("unit", ""),
                    }
                )
        kpis.sort(key=lambda x: x["achievement_pct"])
        return {
            "total_kpis": total_metrics,
            "on_target": total_on_target,
            "on_target_pct": (round(total_on_target / total_metrics * 100, 1) if total_metrics > 0 else 0.0),
            "kpis": kpis,
            "needs_attention": [k for k in kpis if k["achievement_pct"] < 80],
        }

    def trend_analysis(self) -> dict:
        """Analyze trends across all metrics over time."""
        items = self.list_unbound()
        by_metric: dict[str, list[dict]] = {}
        for item in items:
            name = item.get("metric_name", "")
            period = item.get("period", "")
            actual = float(item.get("actual_value", 0))
            if name and period:
                if name not in by_metric:
                    by_metric[name] = []
                by_metric[name].append({"period": period, "value": actual})
        trends: list[dict] = []
        for name, points in by_metric.items():
            points.sort(key=lambda x: x["period"])
            if len(points) >= 2:
                first = points[0]["value"]
                last = points[-1]["value"]
                change = round((last - first) / first * 100, 1) if first > 0 else 0.0
                direction = "improving" if change > 5 else "declining" if change < -5 else "stable"
                values = [p["value"] for p in points]
                avg_val = round(sum(values) / len(values), 2)
                trends.append(
                    {
                        "metric": name,
                        "data_points": len(points),
                        "first_value": first,
                        "last_value": last,
                        "change_pct": change,
                        "direction": direction,
                        "average": avg_val,
                        "min": min(values),
                        "max": max(values),
                    }
                )
        trends.sort(key=lambda x: abs(x["change_pct"]), reverse=True)
        return {
            "metrics_tracked": len(trends),
            "improving": sum(1 for t in trends if t["direction"] == "improving"),
            "declining": sum(1 for t in trends if t["direction"] == "declining"),
            "stable": sum(1 for t in trends if t["direction"] == "stable"),
            "trends": trends,
        }

    def variance_report(self) -> dict:
        """Generate variance analysis against targets."""
        items = self.list_unbound()
        variances: list[dict] = []
        total_positive = 0
        total_negative = 0
        for item in items:
            actual = float(item.get("actual_value", 0))
            target = float(item.get("target_value", 0))
            if target > 0:
                variance = round(actual - target, 2)
                variance_pct = round((actual - target) / target * 100, 1)
                if variance >= 0:
                    total_positive += 1
                else:
                    total_negative += 1
                variances.append(
                    {
                        "metric": item.get("metric_name", ""),
                        "actual": actual,
                        "target": target,
                        "variance": variance,
                        "variance_pct": variance_pct,
                        "department": item.get("department", ""),
                        "favorable": variance >= 0,
                    }
                )
        variances.sort(key=lambda x: x["variance_pct"])
        return {
            "total_metrics": len(variances),
            "favorable": total_positive,
            "unfavorable": total_negative,
            "largest_negative": (variances[0] if variances else {}),
            "largest_positive": (variances[-1] if variances else {}),
            "details": variances,
        }

    def department_comparison(self) -> dict:
        """Compare performance metrics across departments."""
        items = self.list_unbound()
        depts: dict[str, dict] = {}
        for item in items:
            dept = item.get("department", "unassigned")
            actual = float(item.get("actual_value", 0))
            target = float(item.get("target_value", 0))
            if dept not in depts:
                depts[dept] = {
                    "metrics": 0,
                    "total_actual": 0.0,
                    "total_target": 0.0,
                    "on_target": 0,
                }
            depts[dept]["metrics"] += 1
            depts[dept]["total_actual"] += actual
            depts[dept]["total_target"] += target
            if target > 0 and actual >= target * 0.95:
                depts[dept]["on_target"] += 1
        result: list[dict] = []
        for dept, data in depts.items():
            count = data["metrics"]
            performance = (
                round(
                    data["total_actual"] / data["total_target"] * 100,
                    1,
                )
                if data["total_target"] > 0
                else 0.0
            )
            result.append(
                {
                    "department": dept,
                    "metrics_count": count,
                    "overall_performance_pct": performance,
                    "on_target_pct": round(data["on_target"] / count * 100, 1),
                }
            )
        result.sort(
            key=lambda x: x["overall_performance_pct"],
            reverse=True,
        )
        return {"departments": result}

    def forecast_accuracy(self) -> dict:
        """Evaluate accuracy of previous forecasts."""
        items = self.list_unbound()
        accuracies: list[dict] = []
        total_error = 0.0
        count = 0
        for item in items:
            forecast = float(item.get("forecast_value", 0))
            actual = float(item.get("actual_value", 0))
            if forecast > 0 and actual > 0:
                error = abs(actual - forecast)
                error_pct = round(error / actual * 100, 1)
                accuracy = round(100 - error_pct, 1)
                total_error += error_pct
                count += 1
                accuracies.append(
                    {
                        "metric": item.get("metric_name", ""),
                        "forecast": forecast,
                        "actual": actual,
                        "error_pct": error_pct,
                        "accuracy_pct": accuracy,
                        "period": item.get("period", ""),
                    }
                )
        avg_accuracy = round(100 - total_error / count, 1) if count > 0 else 0.0
        accuracies.sort(key=lambda x: x["accuracy_pct"], reverse=True)
        return {
            "forecasts_evaluated": count,
            "avg_accuracy_pct": avg_accuracy,
            "best_forecasts": accuracies[:5],
            "worst_forecasts": accuracies[-5:] if len(accuracies) >= 5 else accuracies,
        }
