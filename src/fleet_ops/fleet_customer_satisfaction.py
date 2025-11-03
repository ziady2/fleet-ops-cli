"""Fleet customer satisfaction tracking."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetCustomerSatisfactionManager(BaseManager):
    """Fleet customer satisfaction and feedback management."""

    COLLECTION_NAME = "fleet_customer_satisfaction"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"customer_id", "survey_type", "rating"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("customer_id", "")) > 100:
            raise ValidationError("customer_id too long (max 100)")
        if len(data.get("survey_type", "")) > 100:
            raise ValidationError("survey_type too long (max 100)")
        rating = data.get("rating", 0)
        if not isinstance(rating, (int, float)) or rating < 1 or rating > 5:
            raise ValidationError("rating must be between 1 and 5")
        if len(data.get("feedback_text", "")) > 2000:
            raise ValidationError("feedback_text too long (max 2000)")

    def _allowed_fields(self) -> set:
        return {
            "complaint_category",
            "customer_id",
            "delivery_id",
            "driver_id",
            "feedback_text",
            "follow_up_required",
            "nps_score",
            "notes",
            "rating",
            "resolution_notes",
            "response_time_hours",
            "route_id",
            "survey_type",
            "tags",
        }

    def satisfaction_overview(self) -> dict:
        """Overview of customer satisfaction metrics."""
        items = self.list_unbound()
        ratings: list[float] = []
        nps_scores: list[float] = []
        by_survey: dict[str, dict] = {}
        for item in items:
            rating = float(item.get("rating", 0))
            nps = item.get("nps_score")
            survey = item.get("survey_type", "general")
            ratings.append(rating)
            if nps is not None:
                nps_scores.append(float(nps))
            if survey not in by_survey:
                by_survey[survey] = {
                    "count": 0,
                    "rating_sum": 0.0,
                }
            by_survey[survey]["count"] += 1
            by_survey[survey]["rating_sum"] += rating
        avg_rating = round(sum(ratings) / len(ratings), 2) if ratings else 0.0
        avg_nps = round(sum(nps_scores) / len(nps_scores), 1) if nps_scores else 0.0
        survey_summary: list[dict] = []
        for survey, data in by_survey.items():
            survey_summary.append(
                {
                    "survey_type": survey,
                    "responses": data["count"],
                    "avg_rating": round(data["rating_sum"] / data["count"], 2),
                }
            )
        return {
            "total_responses": len(items),
            "avg_rating": avg_rating,
            "avg_nps_score": avg_nps,
            "by_survey_type": survey_summary,
        }

    def complaint_analysis(self) -> dict:
        """Analyze customer complaints."""
        items = self.list_unbound()
        by_category: dict[str, int] = {}
        complaints: list[dict] = []
        for item in items:
            cat = item.get("complaint_category", "")
            if cat:
                by_category[cat] = by_category.get(cat, 0) + 1
                complaints.append(
                    {
                        "customer_id": item.get("customer_id", ""),
                        "category": cat,
                        "rating": float(item.get("rating", 0)),
                        "follow_up": item.get("follow_up_required", False),
                    }
                )
        complaints.sort(key=lambda x: x["rating"])
        return {
            "total_complaints": len(complaints),
            "by_category": by_category,
            "worst_complaints": complaints[:10],
        }

    def driver_ratings(self) -> dict:
        """Analyze customer ratings by driver."""
        items = self.list_unbound()
        by_driver: dict[str, dict] = {}
        for item in items:
            did = item.get("driver_id", "")
            rating = float(item.get("rating", 0))
            if did:
                if did not in by_driver:
                    by_driver[did] = {
                        "ratings": [],
                        "complaints": 0,
                    }
                by_driver[did]["ratings"].append(rating)
                if item.get("complaint_category"):
                    by_driver[did]["complaints"] += 1
        result: list[dict] = []
        for did, data in by_driver.items():
            avg = round(sum(data["ratings"]) / len(data["ratings"]), 2)
            result.append(
                {
                    "driver_id": did,
                    "avg_rating": avg,
                    "total_reviews": len(data["ratings"]),
                    "complaints": data["complaints"],
                }
            )
        result.sort(key=lambda x: x["avg_rating"], reverse=True)
        return {"driver_ratings": result}

    def response_performance(self) -> dict:
        """Track response times to customer feedback."""
        items = self.list_unbound()
        response_times: list[float] = []
        follow_up_pending = 0
        follow_up_resolved = 0
        for item in items:
            rt = float(item.get("response_time_hours", 0))
            follow_up = item.get("follow_up_required", False)
            resolution = item.get("resolution_notes", "")
            if rt > 0:
                response_times.append(rt)
            if follow_up:
                if resolution:
                    follow_up_resolved += 1
                else:
                    follow_up_pending += 1
        avg_response = round(sum(response_times) / len(response_times), 1) if response_times else 0.0
        return {
            "avg_response_hours": avg_response,
            "follow_up_pending": follow_up_pending,
            "follow_up_resolved": follow_up_resolved,
        }

    def resolve_feedback(self, feedback_id: str, resolution: str) -> dict:
        """Resolve a customer feedback item."""
        if len(resolution) > 2000:
            raise ValidationError("Resolution too long (max 2000)")
        with self._guarded_write("resolve_feedback", feedback_id) as items:
            item = next((i for i in items if i["id"] == feedback_id), None)
            if not item:
                raise NotFoundError(f"Feedback {feedback_id} not found")
            item["resolution_notes"] = resolution
            item["follow_up_required"] = False
            item["updated_at"] = current_timestamp()
        self._audit(
            "resolve_feedback",
            feedback_id,
            {"resolution_length": len(resolution)},
        )
        return item
