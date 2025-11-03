"""Fleet load optimization and consolidation."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetLoadOptimizationManager(BaseManager):
    """Fleet load consolidation and optimization."""

    COLLECTION_NAME = "fleet_load_optimization"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"plan_id", "region", "optimization_type"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("plan_id", "")) > 100:
            raise ValidationError("plan_id too long (max 100)")
        if len(data.get("region", "")) > 200:
            raise ValidationError("region too long (max 200)")
        if len(data.get("optimization_type", "")) > 100:
            raise ValidationError("optimization_type too long (max 100)")

    def _allowed_fields(self) -> set:
        return {
            "consolidation_savings",
            "current_load_factor",
            "deadhead_miles",
            "empty_miles_pct",
            "notes",
            "optimization_score",
            "optimization_type",
            "plan_id",
            "region",
            "savings_pct",
            "shipments_consolidated",
            "tags",
            "target_load_factor",
            "total_shipments",
            "vehicle_count",
        }

    def consolidation_overview(self) -> dict:
        """Overview of load consolidation efforts."""
        items = self.list_unbound()
        total_savings = 0.0
        total_consolidated = 0
        by_type: dict[str, dict] = {}
        for item in items:
            savings = float(item.get("consolidation_savings", 0))
            consolidated = int(item.get("shipments_consolidated", 0))
            opt_type = item.get("optimization_type", "general")
            total_savings += savings
            total_consolidated += consolidated
            if opt_type not in by_type:
                by_type[opt_type] = {"count": 0, "savings": 0.0}
            by_type[opt_type]["count"] += 1
            by_type[opt_type]["savings"] += savings
        result: list[dict] = []
        for opt_type, data in by_type.items():
            result.append(
                {
                    "type": opt_type,
                    "plans": data["count"],
                    "total_savings": round(data["savings"], 2),
                }
            )
        return {
            "total_plans": len(items),
            "total_savings": round(total_savings, 2),
            "shipments_consolidated": total_consolidated,
            "by_type": result,
        }

    def load_factor_analysis(self) -> dict:
        """Analyze load factors across the fleet."""
        items = self.list_unbound()
        current_factors: list[float] = []
        target_factors: list[float] = []
        below_target: list[dict] = []
        for item in items:
            current = float(item.get("current_load_factor", 0))
            target = float(item.get("target_load_factor", 0))
            if current > 0:
                current_factors.append(current)
            if target > 0:
                target_factors.append(target)
            if current > 0 and target > 0 and current < target:
                below_target.append(
                    {
                        "plan_id": item.get("plan_id", ""),
                        "region": item.get("region", ""),
                        "current": round(current, 1),
                        "target": round(target, 1),
                        "gap": round(target - current, 1),
                    }
                )
        below_target.sort(key=lambda x: x["gap"], reverse=True)
        return {
            "avg_load_factor": (round(sum(current_factors) / len(current_factors), 1) if current_factors else 0.0),
            "avg_target": (round(sum(target_factors) / len(target_factors), 1) if target_factors else 0.0),
            "below_target_count": len(below_target),
            "worst_gaps": below_target[:10],
        }

    def empty_miles_analysis(self) -> dict:
        """Analyze empty/deadhead miles."""
        items = self.list_unbound()
        total_deadhead = 0.0
        empty_pcts: list[float] = []
        by_region: dict[str, dict] = {}
        for item in items:
            dh = float(item.get("deadhead_miles", 0))
            ep = float(item.get("empty_miles_pct", 0))
            region = item.get("region", "unknown")
            total_deadhead += dh
            if ep > 0:
                empty_pcts.append(ep)
            if region not in by_region:
                by_region[region] = {"deadhead": 0.0, "count": 0}
            by_region[region]["deadhead"] += dh
            by_region[region]["count"] += 1
        result: list[dict] = []
        for region, data in by_region.items():
            result.append(
                {
                    "region": region,
                    "total_deadhead_miles": round(data["deadhead"], 1),
                    "plans": data["count"],
                }
            )
        result.sort(key=lambda x: x["total_deadhead_miles"], reverse=True)
        return {
            "total_deadhead_miles": round(total_deadhead, 1),
            "avg_empty_miles_pct": (round(sum(empty_pcts) / len(empty_pcts), 1) if empty_pcts else 0.0),
            "by_region": result,
        }

    def optimization_scores(self) -> dict:
        """Rank optimization plans by score."""
        items = self.list_unbound()
        scored: list[dict] = []
        for item in items:
            score = float(item.get("optimization_score", 0))
            if score > 0:
                scored.append(
                    {
                        "plan_id": item.get("plan_id", ""),
                        "region": item.get("region", ""),
                        "score": round(score, 1),
                        "savings_pct": float(item.get("savings_pct", 0)),
                    }
                )
        scored.sort(key=lambda x: x["score"], reverse=True)
        return {"ranked_plans": scored[:15]}

    def apply_optimization(self, record_id: str, load_factor: float) -> dict:
        """Apply optimization result to a plan."""
        if load_factor < 0 or load_factor > 100:
            raise ValidationError("Load factor must be between 0 and 100")
        with self._guarded_write("apply_optimization", record_id) as items:
            item = next((i for i in items if i["id"] == record_id), None)
            if not item:
                raise NotFoundError(f"Plan {record_id} not found")
            item["current_load_factor"] = load_factor
            item["updated_at"] = current_timestamp()
        self._audit("apply_optimization", record_id, {"load_factor": load_factor})
        return item
