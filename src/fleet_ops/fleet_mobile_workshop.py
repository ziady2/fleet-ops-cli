"""Fleet mobile workshop and field repair management."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetMobileWorkshopManager(BaseManager):
    """Fleet mobile workshop and on-site repair coordination."""

    COLLECTION_NAME = "fleet_mobile_workshop"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"workshop_id", "technician_id", "service_type"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("workshop_id", "")) > 100:
            raise ValidationError("workshop_id too long (max 100)")
        if len(data.get("technician_id", "")) > 100:
            raise ValidationError("technician_id too long (max 100)")
        if len(data.get("service_type", "")) > 100:
            raise ValidationError("service_type too long (max 100)")

    def _allowed_fields(self) -> set:
        return {
            "completion_time_min",
            "equipment_list",
            "labor_cost",
            "location",
            "notes",
            "parts_cost",
            "parts_used",
            "repair_complexity",
            "service_type",
            "tags",
            "technician_id",
            "total_cost",
            "vehicle_serviced",
            "workshop_id",
        }

    def workshop_overview(self) -> dict:
        """Overview of mobile workshop operations."""
        items = self.list_unbound()
        total_cost = 0.0
        total_jobs = len(items)
        by_service: dict[str, int] = {}
        by_tech: dict[str, int] = {}
        for item in items:
            cost = float(item.get("total_cost", 0))
            svc = item.get("service_type", "general")
            tech = item.get("technician_id", "unknown")
            total_cost += cost
            by_service[svc] = by_service.get(svc, 0) + 1
            by_tech[tech] = by_tech.get(tech, 0) + 1
        return {
            "total_jobs": total_jobs,
            "total_cost": round(total_cost, 2),
            "by_service_type": by_service,
            "technicians_active": len(by_tech),
        }

    def technician_performance(self) -> dict:
        """Analyze technician performance."""
        items = self.list_unbound()
        by_tech: dict[str, dict] = {}
        for item in items:
            tech = item.get("technician_id", "unknown")
            time_min = float(item.get("completion_time_min", 0))
            cost = float(item.get("total_cost", 0))
            if tech not in by_tech:
                by_tech[tech] = {"jobs": 0, "time": 0.0, "cost": 0.0}
            by_tech[tech]["jobs"] += 1
            by_tech[tech]["time"] += time_min
            by_tech[tech]["cost"] += cost
        result: list[dict] = []
        for tech, data in by_tech.items():
            avg_time = round(data["time"] / data["jobs"], 1) if data["jobs"] > 0 else 0.0
            result.append(
                {
                    "technician_id": tech,
                    "total_jobs": data["jobs"],
                    "avg_completion_min": avg_time,
                    "total_cost": round(data["cost"], 2),
                }
            )
        result.sort(key=lambda x: x["total_jobs"], reverse=True)
        return {"technician_stats": result}

    def parts_analysis(self) -> dict:
        """Analyze parts usage and costs."""
        items = self.list_unbound()
        total_parts_cost = 0.0
        total_labor_cost = 0.0
        for item in items:
            parts = float(item.get("parts_cost", 0))
            labor = float(item.get("labor_cost", 0))
            total_parts_cost += parts
            total_labor_cost += labor
        total = total_parts_cost + total_labor_cost
        parts_ratio = round(total_parts_cost / total * 100, 1) if total > 0 else 0.0
        return {
            "total_parts_cost": round(total_parts_cost, 2),
            "total_labor_cost": round(total_labor_cost, 2),
            "parts_to_total_ratio_pct": parts_ratio,
        }

    def complexity_report(self) -> dict:
        """Report on repair complexity distribution."""
        items = self.list_unbound()
        by_complexity: dict[str, dict] = {}
        for item in items:
            complexity = item.get("repair_complexity", "standard")
            cost = float(item.get("total_cost", 0))
            time_min = float(item.get("completion_time_min", 0))
            if complexity not in by_complexity:
                by_complexity[complexity] = {"count": 0, "cost": 0.0, "time": 0.0}
            by_complexity[complexity]["count"] += 1
            by_complexity[complexity]["cost"] += cost
            by_complexity[complexity]["time"] += time_min
        result: list[dict] = []
        for cplx, data in by_complexity.items():
            result.append(
                {
                    "complexity": cplx,
                    "jobs": data["count"],
                    "avg_cost": round(data["cost"] / data["count"], 2) if data["count"] > 0 else 0.0,
                    "avg_time_min": round(data["time"] / data["count"], 1) if data["count"] > 0 else 0.0,
                }
            )
        return {"by_complexity": result}

    def complete_job(self, job_id: str, total_cost: float) -> dict:
        """Mark a workshop job as complete."""
        if total_cost < 0:
            raise ValidationError("Total cost cannot be negative")
        with self._guarded_write("complete_job", job_id) as items:
            item = next((i for i in items if i["id"] == job_id), None)
            if not item:
                raise NotFoundError(f"Job {job_id} not found")
            item["total_cost"] = total_cost
            item["updated_at"] = current_timestamp()
        self._audit("complete_job", job_id, {"total_cost": total_cost})
        return item
