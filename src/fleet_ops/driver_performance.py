"""Driver performance evaluation and scoring."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class DriverPerformanceManager(BaseManager):
    """Driver performance evaluation and scoring."""

    COLLECTION_NAME = "driver_performance"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"driver_id", "evaluation_period", "evaluator_name"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("driver_id", "")) > 100:
            raise ValidationError("driver_id too long (max 100)")
        if len(data.get("evaluation_period", "")) > 50:
            raise ValidationError("evaluation_period too long (max 50)")
        if len(data.get("evaluator_name", "")) > 200:
            raise ValidationError("evaluator_name too long (max 200)")
        if len(data.get("feedback", "")) > 2000:
            raise ValidationError("feedback too long (max 2000)")

    def _allowed_fields(self) -> set:
        return {
            "accidents",
            "attendance_score",
            "complaints",
            "compliments",
            "customer_rating",
            "delivery_accuracy_pct",
            "driver_id",
            "evaluation_period",
            "evaluator_name",
            "feedback",
            "fuel_efficiency_score",
            "miles_driven",
            "notes",
            "on_time_delivery_pct",
            "overall_score",
            "safety_score",
            "speed_violations",
            "tags",
            "total_deliveries",
        }

    def performance_rankings(self) -> dict:
        """Rank drivers by overall performance score."""
        items = self.list_unbound()
        drivers: dict[str, dict] = {}
        for item in items:
            did = item.get("driver_id", "")
            if did not in drivers:
                drivers[did] = {
                    "scores": [],
                    "total_deliveries": 0,
                    "total_miles": 0.0,
                    "accidents": 0,
                    "complaints": 0,
                    "compliments": 0,
                }
            overall = float(item.get("overall_score", 0))
            if overall > 0:
                drivers[did]["scores"].append(overall)
            drivers[did]["total_deliveries"] += int(item.get("total_deliveries", 0))
            drivers[did]["total_miles"] += float(item.get("miles_driven", 0))
            drivers[did]["accidents"] += int(item.get("accidents", 0))
            drivers[did]["complaints"] += int(item.get("complaints", 0))
            drivers[did]["compliments"] += int(item.get("compliments", 0))
        rankings: list[dict] = []
        for did, data in drivers.items():
            scores = data["scores"]
            avg_score = round(sum(scores) / len(scores), 1) if scores else 0.0
            rankings.append(
                {
                    "driver_id": did,
                    "avg_score": avg_score,
                    "evaluations": len(scores),
                    "total_deliveries": data["total_deliveries"],
                    "total_miles": round(data["total_miles"], 1),
                    "accidents": data["accidents"],
                    "net_feedback": data["compliments"] - data["complaints"],
                }
            )
        rankings.sort(key=lambda x: x["avg_score"], reverse=True)
        return {
            "total_drivers": len(rankings),
            "rankings": rankings,
        }

    def safety_analysis(self) -> dict:
        """Analyze safety performance across all drivers."""
        items = self.list_unbound()
        total_violations = 0
        total_accidents = 0
        total_miles = 0.0
        safety_scores: list[float] = []
        by_driver: dict[str, dict] = {}
        for item in items:
            violations = int(item.get("speed_violations", 0))
            accidents = int(item.get("accidents", 0))
            miles = float(item.get("miles_driven", 0))
            safety = float(item.get("safety_score", 0))
            did = item.get("driver_id", "")
            total_violations += violations
            total_accidents += accidents
            total_miles += miles
            if safety > 0:
                safety_scores.append(safety)
            if did not in by_driver:
                by_driver[did] = {
                    "violations": 0,
                    "accidents": 0,
                    "miles": 0.0,
                }
            by_driver[did]["violations"] += violations
            by_driver[did]["accidents"] += accidents
            by_driver[did]["miles"] += miles
        accidents_per_million = (
            round(
                total_accidents / (total_miles / 1_000_000),
                2,
            )
            if total_miles > 0
            else 0.0
        )
        avg_safety = (
            round(
                sum(safety_scores) / len(safety_scores),
                1,
            )
            if safety_scores
            else 0.0
        )
        worst = sorted(
            [{"driver_id": k, **v} for k, v in by_driver.items()],
            key=lambda x: x["violations"] + x["accidents"] * 10,
            reverse=True,
        )[:5]
        return {
            "total_violations": total_violations,
            "total_accidents": total_accidents,
            "total_miles": round(total_miles, 1),
            "accidents_per_million_miles": accidents_per_million,
            "avg_safety_score": avg_safety,
            "highest_risk_drivers": worst,
        }

    def delivery_efficiency(self) -> dict:
        """Analyze delivery performance metrics."""
        items = self.list_unbound()
        total_deliveries = 0
        on_time_sum = 0.0
        accuracy_sum = 0.0
        customer_ratings: list[float] = []
        count_with_metrics = 0
        for item in items:
            deliveries = int(item.get("total_deliveries", 0))
            on_time = float(item.get("on_time_delivery_pct", 0))
            accuracy = float(item.get("delivery_accuracy_pct", 0))
            rating = float(item.get("customer_rating", 0))
            total_deliveries += deliveries
            if on_time > 0:
                on_time_sum += on_time
                accuracy_sum += accuracy
                count_with_metrics += 1
            if rating > 0:
                customer_ratings.append(rating)
        avg_on_time = round(on_time_sum / count_with_metrics, 1) if count_with_metrics > 0 else 0.0
        avg_accuracy = round(accuracy_sum / count_with_metrics, 1) if count_with_metrics > 0 else 0.0
        avg_rating = (
            round(
                sum(customer_ratings) / len(customer_ratings),
                2,
            )
            if customer_ratings
            else 0.0
        )
        return {
            "total_deliveries": total_deliveries,
            "avg_on_time_pct": avg_on_time,
            "avg_accuracy_pct": avg_accuracy,
            "avg_customer_rating": avg_rating,
            "evaluations_analyzed": count_with_metrics,
        }

    def improvement_tracking(self) -> dict:
        """Track driver improvement over evaluation periods."""
        items = self.list_unbound()
        by_driver: dict[str, list[dict]] = {}
        for item in items:
            did = item.get("driver_id", "")
            period = item.get("evaluation_period", "")
            score = float(item.get("overall_score", 0))
            if did and period and score > 0:
                if did not in by_driver:
                    by_driver[did] = []
                by_driver[did].append({"period": period, "score": score})
        improving: list[dict] = []
        declining: list[dict] = []
        for did, evals in by_driver.items():
            evals.sort(key=lambda x: x["period"])
            if len(evals) >= 2:
                first = evals[0]["score"]
                last = evals[-1]["score"]
                change = round(last - first, 1)
                change_pct = round(change / first * 100, 1) if first > 0 else 0.0
                entry = {
                    "driver_id": did,
                    "first_score": first,
                    "latest_score": last,
                    "change": change,
                    "change_pct": change_pct,
                    "evaluations": len(evals),
                }
                if change > 0:
                    improving.append(entry)
                elif change < 0:
                    declining.append(entry)
        improving.sort(key=lambda x: x["change_pct"], reverse=True)
        declining.sort(key=lambda x: x["change_pct"])
        return {
            "drivers_improving": len(improving),
            "drivers_declining": len(declining),
            "top_improvers": improving[:5],
            "needs_intervention": declining[:5],
        }

    def update_evaluation(
        self,
        evaluation_id: str,
        overall_score: float,
        feedback: str,
    ) -> dict:
        """Update a driver evaluation with score and feedback."""
        if overall_score < 0 or overall_score > 100:
            raise ValidationError("Score must be between 0 and 100")
        if len(feedback) > 2000:
            raise ValidationError("Feedback too long (max 2000 chars)")
        with self._guarded_write("update_evaluation", evaluation_id) as items:
            item = next(
                (i for i in items if i["id"] == evaluation_id),
                None,
            )
            if not item:
                raise NotFoundError(f"Evaluation {evaluation_id} not found")
            item["overall_score"] = overall_score
            item["feedback"] = feedback
            item["updated_at"] = current_timestamp()
        self._audit(
            "update_evaluation",
            evaluation_id,
            {
                "overall_score": overall_score,
                "feedback_length": len(feedback),
            },
        )
        return item
