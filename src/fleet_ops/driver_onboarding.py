"""Driver onboarding and orientation tracking."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class DriverOnboardingManager(BaseManager):
    """Driver onboarding and orientation tracking."""

    COLLECTION_NAME = "driver_onboarding"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"driver_name", "hire_date", "position"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("driver_name", "")) > 200:
            raise ValidationError("driver_name too long (max 200)")
        if len(data.get("position", "")) > 100:
            raise ValidationError("position too long (max 100)")
        if len(data.get("mentor_assigned", "")) > 200:
            raise ValidationError("mentor_assigned too long (max 200)")
        if len(data.get("emergency_contact_name", "")) > 200:
            raise ValidationError("emergency_contact_name too long (max 200)")

    def _allowed_fields(self) -> set:
        return {
            "background_check_completed",
            "driver_name",
            "drug_test_completed",
            "drug_test_date",
            "emergency_contact_name",
            "emergency_contact_phone",
            "equipment_issued",
            "hire_date",
            "mentor_assigned",
            "mentor_id",
            "mvr_check_completed",
            "notes",
            "orientation_completed",
            "orientation_date",
            "position",
            "probation_end_date",
            "road_test_date",
            "road_test_passed",
            "road_test_score",
            "tags",
            "training_modules_completed",
            "training_modules_total",
            "uniform_size",
        }

    def onboarding_progress_report(self) -> dict:
        """Generate onboarding progress report across all drivers."""
        items = self.list_unbound()
        total = len(items)
        if total == 0:
            return {"total_drivers": 0, "completion_rate": 0.0}
        fully_onboarded = 0
        steps = [
            "orientation_completed",
            "road_test_passed",
            "background_check_completed",
            "drug_test_completed",
            "mvr_check_completed",
        ]
        step_completion: dict[str, int] = {s: 0 for s in steps}
        for item in items:
            all_done = True
            for step in steps:
                if item.get(step):
                    step_completion[step] += 1
                else:
                    all_done = False
            training_total = int(item.get("training_modules_total", 0))
            training_done = int(item.get("training_modules_completed", 0))
            if training_total > 0 and training_done < training_total:
                all_done = False
            if all_done:
                fully_onboarded += 1
        step_rates = {s: round(c / total * 100, 1) for s, c in step_completion.items()}
        return {
            "total_drivers": total,
            "fully_onboarded": fully_onboarded,
            "completion_rate": round(fully_onboarded / total * 100, 1),
            "step_completion_rates": step_rates,
            "bottleneck": (min(step_rates, key=lambda k: step_rates[k]) if step_rates else ""),
        }

    def training_progress(self) -> dict:
        """Analyze training module completion progress."""
        items = self.list_unbound()
        total_modules = 0
        completed_modules = 0
        drivers_behind: list[dict] = []
        for item in items:
            t_total = int(item.get("training_modules_total", 0))
            t_done = int(item.get("training_modules_completed", 0))
            total_modules += t_total
            completed_modules += t_done
            if t_total > 0:
                pct = round(t_done / t_total * 100, 1)
                if pct < 50:
                    drivers_behind.append(
                        {
                            "driver_name": item.get("driver_name", ""),
                            "modules_total": t_total,
                            "modules_completed": t_done,
                            "progress_pct": pct,
                        }
                    )
        drivers_behind.sort(key=lambda x: x["progress_pct"])
        return {
            "total_modules_assigned": total_modules,
            "total_modules_completed": completed_modules,
            "overall_progress": (round(completed_modules / total_modules * 100, 1) if total_modules > 0 else 0.0),
            "drivers_behind_schedule": len(drivers_behind),
            "behind_details": drivers_behind[:10],
        }

    def road_test_analysis(self) -> dict:
        """Analyze road test scores and pass rates."""
        items = self.list_unbound()
        scores: list[float] = []
        passed = 0
        failed = 0
        for item in items:
            score = item.get("road_test_score")
            if score is not None:
                scores.append(float(score))
            if item.get("road_test_passed"):
                passed += 1
            elif item.get("road_test_date"):
                failed += 1
        avg_score = round(sum(scores) / len(scores), 1) if scores else 0.0
        scores.sort()
        median = scores[len(scores) // 2] if scores else 0.0
        total_tested = passed + failed
        return {
            "total_tested": total_tested,
            "passed": passed,
            "failed": failed,
            "pass_rate": (round(passed / total_tested * 100, 1) if total_tested > 0 else 0.0),
            "avg_score": avg_score,
            "median_score": median,
            "min_score": min(scores) if scores else 0.0,
            "max_score": max(scores) if scores else 0.0,
        }

    def mentor_workload(self) -> dict:
        """Analyze mentor assignment workload."""
        items = self.list_unbound()
        mentors: dict[str, dict] = {}
        for item in items:
            mid = item.get("mentor_id", "")
            mentor_name = item.get("mentor_assigned", "")
            if mid or mentor_name:
                key = mid or mentor_name
                if key not in mentors:
                    mentors[key] = {
                        "name": mentor_name,
                        "mentees": 0,
                        "completed": 0,
                    }
                mentors[key]["mentees"] += 1
                if item.get("orientation_completed") and item.get("road_test_passed"):
                    mentors[key]["completed"] += 1
        result: list[dict] = []
        for key, data in mentors.items():
            result.append(
                {
                    "mentor_id": key,
                    "mentor_name": data["name"],
                    "current_mentees": data["mentees"],
                    "successfully_onboarded": data["completed"],
                    "success_rate": (
                        round(
                            data["completed"] / data["mentees"] * 100,
                            1,
                        )
                        if data["mentees"] > 0
                        else 0.0
                    ),
                }
            )
        result.sort(key=lambda x: x["current_mentees"], reverse=True)
        return {
            "mentors": result,
            "total_mentors": len(result),
        }

    def complete_orientation(self, onboarding_id: str) -> dict:
        """Mark orientation as completed for a driver."""
        with self._guarded_write("complete_orientation", onboarding_id) as items:
            item = next(
                (i for i in items if i["id"] == onboarding_id),
                None,
            )
            if not item:
                raise NotFoundError(f"Onboarding record {onboarding_id} not found")
            item["orientation_completed"] = True
            item["orientation_date"] = current_timestamp()
            item["updated_at"] = current_timestamp()
        self._audit("complete_orientation", onboarding_id, {})
        return item
