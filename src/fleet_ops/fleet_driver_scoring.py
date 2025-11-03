"""Fleet domain module: FleetDriverScoringManager."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetDriverScoringManager(BaseManager):
    """Manager for fleet driver scoring and ranking."""

    COLLECTION_NAME = "fleet_driver_scoring"

    SCORE_WEIGHTS = {
        "safety_score": 0.30,
        "fuel_efficiency_score": 0.20,
        "on_time_delivery_pct": 0.20,
        "customer_rating": 0.15,
        "compliance_score": 0.15,
    }

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"driver_id", "evaluation_period", "safety_score", "fuel_efficiency_score"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("driver_id", "")) > 50:
            raise ValidationError("driver_id too long (max 50)")
        if len(data.get("evaluation_period", "")) > 30:
            raise ValidationError("evaluation_period too long (max 30)")
        for field in ("safety_score", "fuel_efficiency_score"):
            val = data.get(field, 0)
            if isinstance(val, (int, float)) and (val < 0 or val > 100):
                raise ValidationError(f"{field} must be 0-100")
        if len(data.get("evaluator_id", "")) > 50:
            raise ValidationError("evaluator_id too long (max 50)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        return {
            "driver_id",
            "evaluation_period",
            "safety_score",
            "fuel_efficiency_score",
            "on_time_delivery_pct",
            "customer_rating",
            "compliance_score",
            "total_trips",
            "total_distance_km",
            "incident_count",
            "evaluator_id",
            "notes",
            "tags",
        }

    def calculate_composite_score(self, record_id: str) -> dict:
        """Weighted composite score from individual metrics."""
        item = self.get(record_id)
        if not item:
            raise NotFoundError(f"Record {record_id} not found")
        weighted_sum = 0.0
        component_scores = {}
        for metric, weight in self.SCORE_WEIGHTS.items():
            val = item.get(metric, 0)
            if not isinstance(val, (int, float)):
                val = 0
            clamped = max(0, min(100, val))
            weighted_contribution = clamped * weight
            weighted_sum += weighted_contribution
            component_scores[metric] = {
                "raw": round(clamped, 2),
                "weight": weight,
                "weighted": round(weighted_contribution, 2),
            }
        grade = (
            "A"
            if weighted_sum >= 90
            else "B" if weighted_sum >= 75 else "C" if weighted_sum >= 60 else "D" if weighted_sum >= 40 else "F"
        )
        return {
            "record_id": record_id,
            "composite_score": round(weighted_sum, 2),
            "grade": grade,
            "components": component_scores,
        }

    def rank_drivers(self) -> list[dict]:
        """Rank all drivers by composite score, best first."""
        items = self.list_unbound()
        scored = []
        for item in items:
            weighted_sum = 0.0
            for metric, weight in self.SCORE_WEIGHTS.items():
                val = item.get(metric, 0)
                if isinstance(val, (int, float)):
                    weighted_sum += max(0, min(100, val)) * weight
            scored.append(
                {
                    "driver_id": item.get("driver_id", ""),
                    "composite_score": round(weighted_sum, 2),
                    "evaluation_period": item.get("evaluation_period", ""),
                }
            )
        scored.sort(key=lambda x: x["composite_score"], reverse=True)
        for idx, s in enumerate(scored):
            s["rank"] = idx + 1
        return scored

    def get_drivers_below_threshold(self, threshold: float = 60.0) -> list[dict]:
        """Drivers with composite score below threshold."""
        items = self.list_unbound()
        result = []
        for item in items:
            weighted_sum = 0.0
            for metric, weight in self.SCORE_WEIGHTS.items():
                val = item.get(metric, 0)
                if isinstance(val, (int, float)):
                    weighted_sum += max(0, min(100, val)) * weight
            if weighted_sum < threshold:
                result.append(item)
        return result

    def update_scores(self, record_id: str, safety_score: float, fuel_score: float) -> dict:
        if safety_score < 0 or safety_score > 100:
            raise ValidationError("safety_score must be 0-100")
        if fuel_score < 0 or fuel_score > 100:
            raise ValidationError("fuel_score must be 0-100")
        with self._guarded_write("update_scores", record_id) as items:
            item = next((i for i in items if i["id"] == record_id), None)
            if not item:
                raise NotFoundError(f"Record {record_id} not found")
            item["safety_score"] = safety_score
            item["fuel_efficiency_score"] = fuel_score
            item["updated_at"] = current_timestamp()
        self._audit("update_scores", record_id, {"safety_score": safety_score, "fuel_score": fuel_score})
        return item

    def get_evaluations_by_driver(self, driver_id: str) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if i.get("driver_id") == driver_id]
