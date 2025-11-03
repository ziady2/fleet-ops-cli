"""Predictive maintenance using historical data patterns."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class PredictiveMaintenanceManager(BaseManager):
    """Predictive maintenance using historical data patterns."""

    COLLECTION_NAME = "predictive_maintenance"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"vehicle_id", "component", "prediction_date"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("vehicle_id", "")) > 100:
            raise ValidationError("vehicle_id too long (max 100)")
        if len(data.get("component", "")) > 200:
            raise ValidationError("component too long (max 200)")
        if len(data.get("prediction_date", "")) > 50:
            raise ValidationError("prediction_date too long (max 50)")
        if len(data.get("failure_description", "")) > 1000:
            raise ValidationError("failure_description too long (max 1000)")

    def _allowed_fields(self) -> set:
        return {
            "component",
            "confidence_pct",
            "cost_estimate",
            "current_hours",
            "current_mileage",
            "data_points_used",
            "failure_description",
            "failure_probability_pct",
            "last_service_date",
            "max_hours",
            "max_mileage",
            "model_version",
            "notes",
            "prediction_date",
            "predicted_failure_date",
            "priority",
            "remaining_life_pct",
            "sensor_readings",
            "severity",
            "tags",
            "vehicle_id",
        }

    def failure_predictions(self) -> dict:
        """List predicted failures sorted by probability."""
        items = self.list_unbound()
        predictions: list[dict] = []
        for item in items:
            prob = float(item.get("failure_probability_pct", 0))
            confidence = float(item.get("confidence_pct", 0))
            cost = float(item.get("cost_estimate", 0))
            risk_score = round(
                prob * 0.6 + (100 - confidence) * 0.2 + min(cost / 100, 20) * 0.2,
                1,
            )
            predictions.append(
                {
                    "vehicle_id": item.get("vehicle_id", ""),
                    "component": item.get("component", ""),
                    "failure_probability": prob,
                    "confidence": confidence,
                    "cost_estimate": cost,
                    "risk_score": risk_score,
                    "predicted_failure_date": item.get("predicted_failure_date", ""),
                    "severity": item.get("severity", ""),
                }
            )
        predictions.sort(key=lambda x: x["risk_score"], reverse=True)
        critical = [p for p in predictions if p["failure_probability"] > 70]
        return {
            "total_predictions": len(predictions),
            "critical_count": len(critical),
            "top_risks": predictions[:10],
            "avg_confidence": (
                round(
                    sum(p["confidence"] for p in predictions) / len(predictions),
                    1,
                )
                if predictions
                else 0.0
            ),
        }

    def component_reliability(self) -> dict:
        """Analyze reliability patterns by component type."""
        items = self.list_unbound()
        by_component: dict[str, dict] = {}
        for item in items:
            comp = item.get("component", "unknown")
            prob = float(item.get("failure_probability_pct", 0))
            remaining = float(item.get("remaining_life_pct", 100))
            cost = float(item.get("cost_estimate", 0))
            if comp not in by_component:
                by_component[comp] = {
                    "count": 0,
                    "total_prob": 0.0,
                    "total_remaining": 0.0,
                    "total_cost": 0.0,
                    "high_risk": 0,
                }
            by_component[comp]["count"] += 1
            by_component[comp]["total_prob"] += prob
            by_component[comp]["total_remaining"] += remaining
            by_component[comp]["total_cost"] += cost
            if prob > 60:
                by_component[comp]["high_risk"] += 1
        result: list[dict] = []
        for comp, data in by_component.items():
            count = data["count"]
            avg_prob = round(data["total_prob"] / count, 1)
            avg_life = round(data["total_remaining"] / count, 1)
            result.append(
                {
                    "component": comp,
                    "predictions": count,
                    "avg_failure_probability": avg_prob,
                    "avg_remaining_life_pct": avg_life,
                    "total_estimated_cost": round(data["total_cost"], 2),
                    "high_risk_count": data["high_risk"],
                }
            )
        result.sort(
            key=lambda x: x["avg_failure_probability"],
            reverse=True,
        )
        return {"components": result}

    def maintenance_schedule_optimization(self) -> dict:
        """Optimize maintenance scheduling based on predictions."""
        items = self.list_unbound()
        by_date: dict[str, list[dict]] = {}
        for item in items:
            pred_date = item.get("predicted_failure_date", "")
            prob = float(item.get("failure_probability_pct", 0))
            cost = float(item.get("cost_estimate", 0))
            if pred_date:
                if pred_date not in by_date:
                    by_date[pred_date] = []
                by_date[pred_date].append(
                    {
                        "vehicle_id": item.get("vehicle_id", ""),
                        "component": item.get("component", ""),
                        "probability": prob,
                        "cost": cost,
                    }
                )
        schedule: list[dict] = []
        for date, preds in sorted(by_date.items()):
            total_cost = sum(p["cost"] for p in preds)
            avg_prob = round(
                sum(p["probability"] for p in preds) / len(preds),
                1,
            )
            schedule.append(
                {
                    "date": date,
                    "vehicles_count": len(preds),
                    "total_estimated_cost": round(total_cost, 2),
                    "avg_probability": avg_prob,
                    "items": preds,
                }
            )
        return {
            "scheduled_dates": len(schedule),
            "total_vehicles": sum(s["vehicles_count"] for s in schedule),
            "total_cost": round(
                sum(s["total_estimated_cost"] for s in schedule),
                2,
            ),
            "schedule": schedule[:15],
        }

    def cost_avoidance_analysis(self) -> dict:
        """Analyze costs avoided through predictive maintenance."""
        items = self.list_unbound()
        total_predicted_cost = 0.0
        preventive_cost_factor = 0.3
        total_items = len(items)
        high_confidence = 0
        by_severity: dict[str, int] = {}
        for item in items:
            cost = float(item.get("cost_estimate", 0))
            confidence = float(item.get("confidence_pct", 0))
            severity = item.get("severity", "unknown")
            total_predicted_cost += cost
            if confidence > 80:
                high_confidence += 1
            by_severity[severity] = by_severity.get(severity, 0) + 1
        preventive_cost = round(
            total_predicted_cost * preventive_cost_factor,
            2,
        )
        avoided_cost = round(total_predicted_cost - preventive_cost, 2)
        return {
            "total_predictions": total_items,
            "total_failure_cost": round(total_predicted_cost, 2),
            "preventive_cost": preventive_cost,
            "cost_avoided": avoided_cost,
            "roi_pct": (
                round(
                    avoided_cost / preventive_cost * 100,
                    1,
                )
                if preventive_cost > 0
                else 0.0
            ),
            "high_confidence_predictions": high_confidence,
            "by_severity": by_severity,
        }

    def mark_serviced(self, record_id: str, service_date: str) -> dict:
        """Mark a predicted maintenance item as serviced."""
        if not service_date or len(service_date) > 50:
            raise ValidationError("Valid service_date required (max 50)")
        with self._guarded_write("mark_serviced", record_id) as items:
            item = next(
                (i for i in items if i["id"] == record_id),
                None,
            )
            if not item:
                raise NotFoundError(f"Prediction {record_id} not found")
            item["last_service_date"] = service_date
            item["failure_probability_pct"] = 0
            item["remaining_life_pct"] = 100
            item["updated_at"] = current_timestamp()
        self._audit(
            "mark_serviced",
            record_id,
            {"service_date": service_date},
        )
        return item
