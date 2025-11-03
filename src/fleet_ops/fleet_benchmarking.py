"""Fleet benchmarking and performance comparison."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetBenchmarkingManager(BaseManager):
    """Fleet performance benchmarking and industry comparison."""

    COLLECTION_NAME = "fleet_benchmarking"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"benchmark_name", "category", "measurement_period"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("benchmark_name", "")) > 200:
            raise ValidationError("benchmark_name too long (max 200)")
        if len(data.get("category", "")) > 100:
            raise ValidationError("category too long (max 100)")
        if len(data.get("measurement_period", "")) > 50:
            raise ValidationError("measurement_period too long (max 50)")

    def _allowed_fields(self) -> set:
        return {
            "benchmark_name",
            "category",
            "fleet_value",
            "improvement_pct",
            "industry_avg",
            "industry_best",
            "measurement_period",
            "notes",
            "percentile_rank",
            "region",
            "tags",
            "target_value",
            "unit_of_measure",
        }

    def benchmark_overview(self) -> dict:
        """Overview of fleet benchmarks."""
        items = self.list_unbound()
        above_avg = 0
        below_avg = 0
        by_category: dict[str, dict] = {}
        for item in items:
            fleet_val = float(item.get("fleet_value", 0))
            ind_avg = float(item.get("industry_avg", 0))
            category = item.get("category", "general")
            if fleet_val >= ind_avg:
                above_avg += 1
            else:
                below_avg += 1
            if category not in by_category:
                by_category[category] = {"above": 0, "below": 0}
            if fleet_val >= ind_avg:
                by_category[category]["above"] += 1
            else:
                by_category[category]["below"] += 1
        result: list[dict] = []
        for cat, data in by_category.items():
            result.append(
                {
                    "category": cat,
                    "above_average": data["above"],
                    "below_average": data["below"],
                }
            )
        total = len(items)
        return {
            "total_benchmarks": total,
            "above_industry_avg": above_avg,
            "below_industry_avg": below_avg,
            "performance_rate_pct": (round(above_avg / total * 100, 1) if total > 0 else 0.0),
            "by_category": result,
        }

    def gap_analysis(self) -> dict:
        """Identify performance gaps vs industry."""
        items = self.list_unbound()
        gaps: list[dict] = []
        for item in items:
            fleet_val = float(item.get("fleet_value", 0))
            ind_avg = float(item.get("industry_avg", 0))
            ind_best = float(item.get("industry_best", 0))
            if ind_avg > 0:
                gap_pct = round((fleet_val - ind_avg) / ind_avg * 100, 1)
                gaps.append(
                    {
                        "benchmark": item.get("benchmark_name", ""),
                        "category": item.get("category", ""),
                        "fleet_value": round(fleet_val, 2),
                        "industry_avg": round(ind_avg, 2),
                        "industry_best": round(ind_best, 2),
                        "gap_pct": gap_pct,
                    }
                )
        gaps.sort(key=lambda x: x["gap_pct"])
        return {"performance_gaps": gaps[:15]}

    def percentile_ranking(self) -> dict:
        """Analyze fleet's percentile ranking."""
        items = self.list_unbound()
        rankings: list[dict] = []
        for item in items:
            rank = float(item.get("percentile_rank", 0))
            if rank > 0:
                rankings.append(
                    {
                        "benchmark": item.get("benchmark_name", ""),
                        "category": item.get("category", ""),
                        "percentile": round(rank, 1),
                    }
                )
        rankings.sort(key=lambda x: x["percentile"])
        avg_rank = round(sum(r["percentile"] for r in rankings) / len(rankings), 1) if rankings else 0.0
        return {
            "avg_percentile_rank": avg_rank,
            "lowest_rankings": rankings[:5],
            "highest_rankings": rankings[-5:] if len(rankings) >= 5 else rankings,
        }

    def improvement_tracking(self) -> dict:
        """Track improvement trends over time."""
        items = self.list_unbound()
        improvements: list[dict] = []
        for item in items:
            imp = float(item.get("improvement_pct", 0))
            if imp != 0:
                improvements.append(
                    {
                        "benchmark": item.get("benchmark_name", ""),
                        "improvement_pct": round(imp, 1),
                        "period": item.get("measurement_period", ""),
                    }
                )
        improvements.sort(key=lambda x: x["improvement_pct"])
        return {"improvements": improvements}

    def update_fleet_value(self, record_id: str, fleet_value: float) -> dict:
        """Update the fleet's benchmark value."""
        with self._guarded_write("update_fleet_value", record_id) as items:
            item = next((i for i in items if i["id"] == record_id), None)
            if not item:
                raise NotFoundError(f"Benchmark {record_id} not found")
            old_val = float(item.get("fleet_value", 0))
            item["fleet_value"] = fleet_value
            if old_val > 0:
                item["improvement_pct"] = round((fleet_value - old_val) / old_val * 100, 1)
            item["updated_at"] = current_timestamp()
        self._audit("update_fleet_value", record_id, {"fleet_value": fleet_value})
        return item
