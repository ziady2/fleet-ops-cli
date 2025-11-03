"""Fleet sustainability metrics and green initiatives."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetSustainabilityManager(BaseManager):
    """Fleet sustainability and environmental metrics."""

    COLLECTION_NAME = "fleet_sustainability"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"initiative_name", "category", "start_date"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("initiative_name", "")) > 300:
            raise ValidationError("initiative_name too long (max 300)")
        if len(data.get("category", "")) > 100:
            raise ValidationError("category too long (max 100)")
        if len(data.get("start_date", "")) > 50:
            raise ValidationError("start_date too long (max 50)")
        if len(data.get("description", "")) > 2000:
            raise ValidationError("description too long (max 2000)")

    def _allowed_fields(self) -> set:
        return {
            "budget_allocated",
            "budget_spent",
            "carbon_offset_tons",
            "category",
            "co2_reduction_target_pct",
            "co2_reduced_tons",
            "completion_pct",
            "description",
            "end_date",
            "energy_saved_kwh",
            "fuel_saved_gallons",
            "initiative_name",
            "notes",
            "reporting_period",
            "responsible_dept",
            "roi_pct",
            "start_date",
            "tags",
            "trees_planted",
            "waste_diverted_tons",
            "water_saved_gallons",
        }

    def sustainability_dashboard(self) -> dict:
        """Generate sustainability dashboard metrics."""
        items = self.list_unbound()
        total_co2_reduced = 0.0
        total_fuel_saved = 0.0
        total_energy_saved = 0.0
        total_waste_diverted = 0.0
        total_water_saved = 0.0
        total_trees = 0
        total_offset = 0.0
        for item in items:
            total_co2_reduced += float(item.get("co2_reduced_tons", 0))
            total_fuel_saved += float(item.get("fuel_saved_gallons", 0))
            total_energy_saved += float(item.get("energy_saved_kwh", 0))
            total_waste_diverted += float(item.get("waste_diverted_tons", 0))
            total_water_saved += float(item.get("water_saved_gallons", 0))
            total_trees += int(item.get("trees_planted", 0))
            total_offset += float(item.get("carbon_offset_tons", 0))
        return {
            "total_initiatives": len(items),
            "co2_reduced_tons": round(total_co2_reduced, 2),
            "carbon_offset_tons": round(total_offset, 2),
            "net_carbon_impact": round(total_co2_reduced + total_offset, 2),
            "fuel_saved_gallons": round(total_fuel_saved, 2),
            "energy_saved_kwh": round(total_energy_saved, 2),
            "waste_diverted_tons": round(total_waste_diverted, 2),
            "water_saved_gallons": round(total_water_saved, 2),
            "trees_planted": total_trees,
        }

    def initiative_progress(self) -> dict:
        """Track progress across all sustainability initiatives."""
        items = self.list_unbound()
        by_category: dict[str, dict] = {}
        completed = 0
        in_progress = 0
        for item in items:
            cat = item.get("category", "other")
            completion = float(item.get("completion_pct", 0))
            budget = float(item.get("budget_allocated", 0))
            spent = float(item.get("budget_spent", 0))
            if completion >= 100:
                completed += 1
            else:
                in_progress += 1
            if cat not in by_category:
                by_category[cat] = {
                    "count": 0,
                    "total_completion": 0.0,
                    "total_budget": 0.0,
                    "total_spent": 0.0,
                }
            by_category[cat]["count"] += 1
            by_category[cat]["total_completion"] += completion
            by_category[cat]["total_budget"] += budget
            by_category[cat]["total_spent"] += spent
        categories: list[dict] = []
        for cat, data in by_category.items():
            count = data["count"]
            avg_completion = round(data["total_completion"] / count, 1)
            budget_util = (
                round(
                    data["total_spent"] / data["total_budget"] * 100,
                    1,
                )
                if data["total_budget"] > 0
                else 0.0
            )
            categories.append(
                {
                    "category": cat,
                    "initiatives": count,
                    "avg_completion_pct": avg_completion,
                    "budget_utilization_pct": budget_util,
                    "total_budget": round(data["total_budget"], 2),
                }
            )
        categories.sort(
            key=lambda x: x["avg_completion_pct"],
            reverse=True,
        )
        return {
            "total_initiatives": len(items),
            "completed": completed,
            "in_progress": in_progress,
            "categories": categories,
        }

    def roi_analysis(self) -> dict:
        """Analyze return on investment for green initiatives."""
        items = self.list_unbound()
        total_budget = 0.0
        total_spent = 0.0
        roi_values: list[dict] = []
        for item in items:
            budget = float(item.get("budget_allocated", 0))
            spent = float(item.get("budget_spent", 0))
            roi = float(item.get("roi_pct", 0))
            total_budget += budget
            total_spent += spent
            if spent > 0:
                roi_values.append(
                    {
                        "initiative": item.get("initiative_name", ""),
                        "category": item.get("category", ""),
                        "budget": budget,
                        "spent": spent,
                        "roi_pct": roi,
                        "co2_reduced": float(item.get("co2_reduced_tons", 0)),
                    }
                )
        roi_values.sort(key=lambda x: x["roi_pct"], reverse=True)
        avg_roi = (
            round(
                sum(r["roi_pct"] for r in roi_values) / len(roi_values),
                1,
            )
            if roi_values
            else 0.0
        )
        return {
            "total_budget": round(total_budget, 2),
            "total_spent": round(total_spent, 2),
            "avg_roi_pct": avg_roi,
            "best_roi": roi_values[:5],
            "worst_roi": roi_values[-5:] if len(roi_values) >= 5 else roi_values,
        }

    def carbon_reduction_target(self) -> dict:
        """Track progress toward carbon reduction targets."""
        items = self.list_unbound()
        total_target = 0.0
        total_actual = 0.0
        by_period: dict[str, dict] = {}
        for item in items:
            target_pct = float(item.get("co2_reduction_target_pct", 0))
            co2 = float(item.get("co2_reduced_tons", 0))
            period = item.get("reporting_period", "unknown")
            total_target += target_pct
            total_actual += co2
            if period not in by_period:
                by_period[period] = {
                    "target": 0.0,
                    "actual": 0.0,
                    "count": 0,
                }
            by_period[period]["target"] += target_pct
            by_period[period]["actual"] += co2
            by_period[period]["count"] += 1
        periods: list[dict] = []
        for period, data in by_period.items():
            periods.append(
                {
                    "period": period,
                    "avg_target_pct": round(
                        data["target"] / data["count"],
                        1,
                    ),
                    "co2_reduced_tons": round(data["actual"], 2),
                    "initiatives": data["count"],
                }
            )
        periods.sort(key=lambda x: x["period"])
        return {
            "total_co2_reduced_tons": round(total_actual, 2),
            "periods": periods,
        }

    def mark_completed(self, initiative_id: str) -> dict:
        """Mark a sustainability initiative as completed."""
        with self._guarded_write("mark_completed", initiative_id) as items:
            item = next(
                (i for i in items if i["id"] == initiative_id),
                None,
            )
            if not item:
                raise NotFoundError(f"Initiative {initiative_id} not found")
            item["completion_pct"] = 100
            item["updated_at"] = current_timestamp()
        self._audit("mark_completed", initiative_id, {})
        return item
