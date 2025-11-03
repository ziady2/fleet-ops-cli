"""Driver incentive programs and performance bonuses."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class DriverIncentivesManager(BaseManager):
    """Driver incentive programs and performance bonuses."""

    COLLECTION_NAME = "driver_incentives"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"driver_id", "program_name", "incentive_type"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("driver_id", "")) > 100:
            raise ValidationError("driver_id too long (max 100)")
        if len(data.get("program_name", "")) > 200:
            raise ValidationError("program_name too long (max 200)")
        if len(data.get("target_metric", "")) > 100:
            raise ValidationError("target_metric too long (max 100)")

    def _allowed_fields(self) -> set:
        return {
            "achievement_pct",
            "actual_value",
            "bonus_amount",
            "driver_id",
            "fuel_savings_bonus",
            "incentive_type",
            "max_payout",
            "mileage_bonus",
            "notes",
            "on_time_bonus",
            "payout_date",
            "period_end",
            "period_start",
            "program_name",
            "referral_bonus",
            "safety_bonus",
            "tags",
            "target_metric",
            "target_value",
            "tier",
        }

    def calculate_achievement(self, incentive_id: str) -> dict:
        """Compute calculate achievement."""

        item = self.get(incentive_id)
        if not item:
            raise NotFoundError(f"Incentive {incentive_id} not found")
        target = float(item.get("target_value", 0))
        actual = float(item.get("actual_value", 0))
        max_payout = float(item.get("max_payout", 0))
        achievement_pct = round(actual / target * 100, 1) if target > 0 else 0.0
        tier = (
            "platinum"
            if achievement_pct >= 120
            else (
                "gold"
                if achievement_pct >= 100
                else "silver" if achievement_pct >= 80 else "bronze" if achievement_pct >= 60 else "none"
            )
        )
        tier_multipliers = {"platinum": 1.5, "gold": 1.0, "silver": 0.75, "bronze": 0.5, "none": 0}
        base_bonus = float(item.get("bonus_amount", 0))
        calculated_bonus = round(base_bonus * tier_multipliers[tier], 2)
        if max_payout > 0:
            calculated_bonus = min(calculated_bonus, max_payout)
        return {
            "incentive_id": incentive_id,
            "target": target,
            "actual": actual,
            "achievement_pct": achievement_pct,
            "tier": tier,
            "base_bonus": base_bonus,
            "calculated_bonus": calculated_bonus,
            "exceeded_target": achievement_pct > 100,
        }

    def program_roi_analysis(self, program_name: str, operational_savings: float) -> dict:
        """Compute program roi analysis."""

        if not program_name:
            raise ValidationError("Program name is required")
        items = self.list_unbound()
        program_items = [i for i in items if i.get("program_name") == program_name]
        total_payouts = 0.0
        participants = set()
        achieved_target = 0
        for item in program_items:
            bonus = float(item.get("bonus_amount", 0))
            total_payouts += bonus
            participants.add(item.get("driver_id", ""))
            if float(item.get("achievement_pct", 0)) >= 100:
                achieved_target += 1
        roi = round((operational_savings - total_payouts) / total_payouts * 100, 1) if total_payouts > 0 else 0.0
        net_benefit = round(operational_savings - total_payouts, 2)
        return {
            "program_name": program_name,
            "total_payouts": round(total_payouts, 2),
            "operational_savings": operational_savings,
            "net_benefit": net_benefit,
            "roi_pct": roi,
            "participants": len(participants),
            "target_achievement_rate": round(achieved_target / len(program_items) * 100, 1) if program_items else 0.0,
            "cost_per_participant": round(total_payouts / len(participants), 2) if participants else 0.0,
            "profitable": net_benefit > 0,
        }

    def driver_earnings_leaderboard(self, limit: int = 10) -> list[dict]:
        """Compute driver earnings leaderboard."""

        items = self.list_unbound()
        driver_totals: dict[str, dict] = {}
        for item in items:
            did = item.get("driver_id", "")
            if did not in driver_totals:
                driver_totals[did] = {
                    "total_earned": 0.0,
                    "programs": set(),
                    "incentives_count": 0,
                    "avg_achievement": 0.0,
                    "achievement_sum": 0.0,
                }
            bonus = float(item.get("bonus_amount", 0))
            achievement = float(item.get("achievement_pct", 0))
            driver_totals[did]["total_earned"] += bonus
            driver_totals[did]["programs"].add(item.get("program_name", ""))
            driver_totals[did]["incentives_count"] += 1
            driver_totals[did]["achievement_sum"] += achievement
        result: list[dict] = []
        for did, data in driver_totals.items():
            count = data["incentives_count"]
            result.append(
                {
                    "driver_id": did,
                    "total_earned": round(data["total_earned"], 2),
                    "programs_participated": len(data["programs"]),
                    "incentives_earned": count,
                    "avg_achievement_pct": round(data["achievement_sum"] / count, 1) if count > 0 else 0.0,
                }
            )
        result.sort(key=lambda x: x["total_earned"], reverse=True)
        return result[:limit]

    def payout_forecast(self, period: str) -> dict:
        """Compute payout forecast."""

        if not period or len(period) > 20:
            raise ValidationError("Period is required and must be under 20 chars")
        items = self.list_unbound()
        period_items = [i for i in items if i.get("period_end", "").startswith(period)]
        total_potential = 0.0
        total_likely = 0.0
        by_type: dict[str, float] = {}
        for item in period_items:
            max_pay = float(item.get("max_payout", 0)) or float(item.get("bonus_amount", 0))
            achievement = float(item.get("achievement_pct", 0))
            total_potential += max_pay
            projected = max_pay * min(achievement / 100, 1.5) if achievement > 0 else max_pay * 0.7
            total_likely += projected
            itype = item.get("incentive_type", "unknown")
            by_type[itype] = by_type.get(itype, 0) + projected
        return {
            "period": period,
            "eligible_incentives": len(period_items),
            "total_potential_payout": round(total_potential, 2),
            "projected_payout": round(total_likely, 2),
            "payout_by_type": {k: round(v, 2) for k, v in by_type.items()},
            "budget_utilization_pct": round(total_likely / total_potential * 100, 1) if total_potential > 0 else 0.0,
        }

    def award_bonus(self, incentive_id: str, bonus_amount: float, payout_date: str) -> dict:
        """Compute award bonus."""

        if bonus_amount < 0:
            raise ValidationError("Bonus amount cannot be negative")
        if not payout_date:
            raise ValidationError("Payout date is required")
        with self._guarded_write("award_bonus", incentive_id) as items:
            item = next((i for i in items if i["id"] == incentive_id), None)
            if not item:
                raise NotFoundError(f"Incentive {incentive_id} not found")
            item["bonus_amount"] = bonus_amount
            item["payout_date"] = payout_date
            item["updated_at"] = current_timestamp()
        self._audit(
            "award_bonus",
            incentive_id,
            {
                "bonus_amount": bonus_amount,
                "payout_date": payout_date,
            },
        )
        return item
