"""Driver behavior analytics and scoring."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class DriverBehaviorManager(BaseManager):
    """Driver behavior analytics and scoring."""

    COLLECTION_NAME = "driver_behavior"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"driver_id", "trip_id", "recording_date"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("driver_id", "")) > 100:
            raise ValidationError("driver_id too long (max 100)")
        if len(data.get("trip_id", "")) > 100:
            raise ValidationError("trip_id too long (max 100)")
        if len(data.get("recording_date", "")) > 50:
            raise ValidationError("recording_date too long (max 50)")
        if len(data.get("coaching_notes", "")) > 2000:
            raise ValidationError("coaching_notes too long (max 2000)")

    def _allowed_fields(self) -> set:
        return {
            "acceleration_events",
            "coaching_completed",
            "coaching_notes",
            "cornering_events",
            "distraction_events",
            "driver_id",
            "fuel_waste_pct",
            "harsh_braking_events",
            "idle_time_minutes",
            "max_speed_kmh",
            "notes",
            "overall_score",
            "phone_usage_events",
            "recording_date",
            "seatbelt_violations",
            "speeding_events",
            "speeding_pct",
            "tags",
            "total_distance_km",
            "total_time_minutes",
            "trip_id",
            "vehicle_id",
        }

    def behavior_scorecard(self) -> dict:
        """Generate fleet-wide driver behavior scorecard."""
        items = self.list_unbound()
        by_driver: dict[str, dict] = {}
        for item in items:
            did = item.get("driver_id", "")
            score = float(item.get("overall_score", 0))
            braking = int(item.get("harsh_braking_events", 0))
            speeding = int(item.get("speeding_events", 0))
            distraction = int(item.get("distraction_events", 0))
            phone = int(item.get("phone_usage_events", 0))
            distance = float(item.get("total_distance_km", 0))
            if did not in by_driver:
                by_driver[did] = {
                    "scores": [],
                    "total_braking": 0,
                    "total_speeding": 0,
                    "total_distraction": 0,
                    "total_phone": 0,
                    "total_distance": 0.0,
                    "trips": 0,
                }
            if score > 0:
                by_driver[did]["scores"].append(score)
            by_driver[did]["total_braking"] += braking
            by_driver[did]["total_speeding"] += speeding
            by_driver[did]["total_distraction"] += distraction
            by_driver[did]["total_phone"] += phone
            by_driver[did]["total_distance"] += distance
            by_driver[did]["trips"] += 1
        rankings: list[dict] = []
        for did, data in by_driver.items():
            scores = data["scores"]
            avg_score = round(sum(scores) / len(scores), 1) if scores else 0.0
            total_events = (
                data["total_braking"] + data["total_speeding"] + data["total_distraction"] + data["total_phone"]
            )
            events_per_100km = (
                round(
                    total_events / (data["total_distance"] / 100),
                    2,
                )
                if data["total_distance"] > 0
                else 0.0
            )
            rankings.append(
                {
                    "driver_id": did,
                    "avg_score": avg_score,
                    "trips": data["trips"],
                    "events_per_100km": events_per_100km,
                    "total_distance_km": round(data["total_distance"], 1),
                }
            )
        rankings.sort(key=lambda x: x["avg_score"], reverse=True)
        all_scores = [r["avg_score"] for r in rankings if r["avg_score"] > 0]
        return {
            "total_drivers": len(rankings),
            "fleet_avg_score": (round(sum(all_scores) / len(all_scores), 1) if all_scores else 0.0),
            "top_performers": rankings[:5],
            "needs_coaching": rankings[-5:] if len(rankings) >= 5 else rankings,
        }

    def event_analysis(self) -> dict:
        """Analyze distribution of safety events."""
        items = self.list_unbound()
        total_braking = 0
        total_speeding = 0
        total_acceleration = 0
        total_cornering = 0
        total_distraction = 0
        total_phone = 0
        total_seatbelt = 0
        total_distance = 0.0
        for item in items:
            total_braking += int(item.get("harsh_braking_events", 0))
            total_speeding += int(item.get("speeding_events", 0))
            total_acceleration += int(item.get("acceleration_events", 0))
            total_cornering += int(item.get("cornering_events", 0))
            total_distraction += int(item.get("distraction_events", 0))
            total_phone += int(item.get("phone_usage_events", 0))
            total_seatbelt += int(item.get("seatbelt_violations", 0))
            total_distance += float(item.get("total_distance_km", 0))
        total_events = (
            total_braking
            + total_speeding
            + total_acceleration
            + total_cornering
            + total_distraction
            + total_phone
            + total_seatbelt
        )
        return {
            "total_events": total_events,
            "total_distance_km": round(total_distance, 1),
            "events_per_100km": (
                round(
                    total_events / (total_distance / 100),
                    2,
                )
                if total_distance > 0
                else 0.0
            ),
            "breakdown": {
                "harsh_braking": total_braking,
                "speeding": total_speeding,
                "hard_acceleration": total_acceleration,
                "sharp_cornering": total_cornering,
                "distraction": total_distraction,
                "phone_usage": total_phone,
                "seatbelt": total_seatbelt,
            },
        }

    def fuel_waste_report(self) -> dict:
        """Analyze fuel waste from poor driving behavior."""
        items = self.list_unbound()
        total_distance = 0.0
        total_idle_time = 0
        waste_values: list[float] = []
        speeding_pcts: list[float] = []
        by_driver: dict[str, dict] = {}
        for item in items:
            did = item.get("driver_id", "")
            waste = float(item.get("fuel_waste_pct", 0))
            idle = int(item.get("idle_time_minutes", 0))
            speed_pct = float(item.get("speeding_pct", 0))
            distance = float(item.get("total_distance_km", 0))
            total_distance += distance
            total_idle_time += idle
            if waste > 0:
                waste_values.append(waste)
            if speed_pct > 0:
                speeding_pcts.append(speed_pct)
            if did not in by_driver:
                by_driver[did] = {
                    "waste": 0.0,
                    "idle": 0,
                    "records": 0,
                }
            by_driver[did]["waste"] += waste
            by_driver[did]["idle"] += idle
            by_driver[did]["records"] += 1
        worst_wasters: list[dict] = []
        for did, data in by_driver.items():
            avg_waste = round(data["waste"] / data["records"], 1)
            worst_wasters.append(
                {
                    "driver_id": did,
                    "avg_fuel_waste_pct": avg_waste,
                    "total_idle_minutes": data["idle"],
                }
            )
        worst_wasters.sort(
            key=lambda x: x["avg_fuel_waste_pct"],
            reverse=True,
        )
        return {
            "avg_fuel_waste_pct": (
                round(
                    sum(waste_values) / len(waste_values),
                    1,
                )
                if waste_values
                else 0.0
            ),
            "total_idle_minutes": total_idle_time,
            "avg_speeding_pct": (
                round(
                    sum(speeding_pcts) / len(speeding_pcts),
                    1,
                )
                if speeding_pcts
                else 0.0
            ),
            "worst_fuel_wasters": worst_wasters[:5],
        }

    def coaching_effectiveness(self) -> dict:
        """Analyze effectiveness of driver coaching programs."""
        items = self.list_unbound()
        coached: list[dict] = []
        not_coached: list[dict] = []
        for item in items:
            score = float(item.get("overall_score", 0))
            coaching = item.get("coaching_completed", False)
            if score > 0:
                entry = {
                    "driver_id": item.get("driver_id", ""),
                    "score": score,
                }
                if coaching:
                    coached.append(entry)
                else:
                    not_coached.append(entry)
        avg_coached = (
            round(
                sum(c["score"] for c in coached) / len(coached),
                1,
            )
            if coached
            else 0.0
        )
        avg_not_coached = (
            round(
                sum(c["score"] for c in not_coached) / len(not_coached),
                1,
            )
            if not_coached
            else 0.0
        )
        improvement = round(avg_coached - avg_not_coached, 1)
        return {
            "coached_drivers": len(coached),
            "uncoached_drivers": len(not_coached),
            "avg_coached_score": avg_coached,
            "avg_uncoached_score": avg_not_coached,
            "coaching_impact": improvement,
        }

    def add_coaching_notes(self, record_id: str, notes: str) -> dict:
        """Add coaching notes to a behavior record."""
        if len(notes) > 2000:
            raise ValidationError("Coaching notes too long (max 2000)")
        with self._guarded_write("add_coaching_notes", record_id) as items:
            item = next(
                (i for i in items if i["id"] == record_id),
                None,
            )
            if not item:
                raise NotFoundError(f"Behavior record {record_id} not found")
            item["coaching_notes"] = notes
            item["coaching_completed"] = True
            item["updated_at"] = current_timestamp()
        self._audit(
            "add_coaching_notes",
            record_id,
            {"notes_length": len(notes)},
        )
        return item
