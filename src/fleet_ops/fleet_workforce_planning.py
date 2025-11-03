"""Fleet workforce planning and staffing."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetWorkforcePlanningManager(BaseManager):
    """Fleet workforce planning and driver staffing."""

    COLLECTION_NAME = "fleet_workforce_planning"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"planning_period", "region", "role"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("planning_period", "")) > 50:
            raise ValidationError("planning_period too long (max 50)")
        if len(data.get("region", "")) > 200:
            raise ValidationError("region too long (max 200)")
        if len(data.get("role", "")) > 100:
            raise ValidationError("role too long (max 100)")

    def _allowed_fields(self) -> set:
        return {
            "attrition_rate_pct",
            "avg_hours_per_week",
            "avg_tenure_months",
            "certification_requirements",
            "current_headcount",
            "hiring_pipeline",
            "labor_cost_per_hour",
            "notes",
            "open_positions",
            "overtime_hours",
            "planning_period",
            "region",
            "required_headcount",
            "retention_rate_pct",
            "role",
            "tags",
            "training_hours_required",
        }

    def staffing_overview(self) -> dict:
        """Overview of fleet workforce staffing."""
        items = self.list_unbound()
        total_current = 0
        total_required = 0
        total_open = 0
        by_role: dict[str, dict] = {}
        for item in items:
            current = int(item.get("current_headcount", 0))
            required = int(item.get("required_headcount", 0))
            open_pos = int(item.get("open_positions", 0))
            role_name = item.get("role", "unknown")
            total_current += current
            total_required += required
            total_open += open_pos
            if role_name not in by_role:
                by_role[role_name] = {
                    "current": 0,
                    "required": 0,
                    "open": 0,
                }
            by_role[role_name]["current"] += current
            by_role[role_name]["required"] += required
            by_role[role_name]["open"] += open_pos
        role_summary: list[dict] = []
        for role_name, data in by_role.items():
            role_summary.append(
                {
                    "role": role_name,
                    "current": data["current"],
                    "required": data["required"],
                    "gap": data["required"] - data["current"],
                    "open_positions": data["open"],
                }
            )
        role_summary.sort(key=lambda x: x["gap"], reverse=True)
        return {
            "total_current_headcount": total_current,
            "total_required_headcount": total_required,
            "total_open_positions": total_open,
            "staffing_gap": total_required - total_current,
            "by_role": role_summary,
        }

    def retention_analysis(self) -> dict:
        """Analyze workforce retention and attrition."""
        items = self.list_unbound()
        retention_rates: list[float] = []
        attrition_rates: list[float] = []
        tenure_data: list[float] = []
        by_region: dict[str, dict] = {}
        for item in items:
            retention = float(item.get("retention_rate_pct", 0))
            attrition = float(item.get("attrition_rate_pct", 0))
            tenure = float(item.get("avg_tenure_months", 0))
            region = item.get("region", "unknown")
            if retention > 0:
                retention_rates.append(retention)
            if attrition > 0:
                attrition_rates.append(attrition)
            if tenure > 0:
                tenure_data.append(tenure)
            if region not in by_region:
                by_region[region] = {
                    "retention_sum": 0.0,
                    "attrition_sum": 0.0,
                    "count": 0,
                }
            by_region[region]["retention_sum"] += retention
            by_region[region]["attrition_sum"] += attrition
            by_region[region]["count"] += 1
        region_summary: list[dict] = []
        for region, data in by_region.items():
            count = data["count"]
            region_summary.append(
                {
                    "region": region,
                    "avg_retention_pct": round(data["retention_sum"] / count, 1),
                    "avg_attrition_pct": round(data["attrition_sum"] / count, 1),
                }
            )
        return {
            "avg_retention_pct": (round(sum(retention_rates) / len(retention_rates), 1) if retention_rates else 0.0),
            "avg_attrition_pct": (round(sum(attrition_rates) / len(attrition_rates), 1) if attrition_rates else 0.0),
            "avg_tenure_months": (round(sum(tenure_data) / len(tenure_data), 1) if tenure_data else 0.0),
            "by_region": region_summary,
        }

    def labor_cost_analysis(self) -> dict:
        """Analyze labor costs across the fleet."""
        items = self.list_unbound()
        total_labor_cost = 0.0
        total_overtime = 0.0
        by_role: dict[str, dict] = {}
        for item in items:
            rate = float(item.get("labor_cost_per_hour", 0))
            hours = float(item.get("avg_hours_per_week", 0))
            overtime = float(item.get("overtime_hours", 0))
            headcount = int(item.get("current_headcount", 0))
            role_name = item.get("role", "unknown")
            weekly_cost = rate * hours * headcount
            overtime_cost = rate * 1.5 * overtime * headcount
            total_labor_cost += weekly_cost
            total_overtime += overtime_cost
            if role_name not in by_role:
                by_role[role_name] = {
                    "weekly_cost": 0.0,
                    "overtime_cost": 0.0,
                    "headcount": 0,
                }
            by_role[role_name]["weekly_cost"] += weekly_cost
            by_role[role_name]["overtime_cost"] += overtime_cost
            by_role[role_name]["headcount"] += headcount
        result: list[dict] = []
        for role_name, data in by_role.items():
            result.append(
                {
                    "role": role_name,
                    "headcount": data["headcount"],
                    "weekly_labor_cost": round(data["weekly_cost"], 2),
                    "weekly_overtime_cost": round(data["overtime_cost"], 2),
                }
            )
        result.sort(key=lambda x: x["weekly_labor_cost"], reverse=True)
        return {
            "total_weekly_labor_cost": round(total_labor_cost, 2),
            "total_weekly_overtime": round(total_overtime, 2),
            "by_role": result,
        }

    def training_needs(self) -> dict:
        """Identify training needs across the workforce."""
        items = self.list_unbound()
        by_role: dict[str, dict] = {}
        total_training_hours = 0.0
        for item in items:
            role_name = item.get("role", "unknown")
            training = float(item.get("training_hours_required", 0))
            certs = item.get("certification_requirements", "")
            headcount = int(item.get("current_headcount", 0))
            total_training_hours += training * headcount
            if role_name not in by_role:
                by_role[role_name] = {
                    "training_hours": 0.0,
                    "headcount": 0,
                    "certifications": set(),
                }
            by_role[role_name]["training_hours"] += training
            by_role[role_name]["headcount"] += headcount
            if certs:
                by_role[role_name]["certifications"].add(certs)
        result: list[dict] = []
        for role_name, data in by_role.items():
            result.append(
                {
                    "role": role_name,
                    "headcount": data["headcount"],
                    "training_hours_per_person": round(data["training_hours"], 1),
                    "certifications": list(data["certifications"]),
                }
            )
        return {
            "total_training_hours": round(total_training_hours, 1),
            "by_role": result,
        }

    def update_headcount(self, record_id: str, current: int, required: int) -> dict:
        """Update headcount numbers."""
        if current < 0:
            raise ValidationError("Current headcount cannot be negative")
        if required < 0:
            raise ValidationError("Required headcount cannot be negative")
        with self._guarded_write("update_headcount", record_id) as items:
            item = next((i for i in items if i["id"] == record_id), None)
            if not item:
                raise NotFoundError(f"Record {record_id} not found")
            item["current_headcount"] = current
            item["required_headcount"] = required
            item["open_positions"] = max(0, required - current)
            item["updated_at"] = current_timestamp()
        self._audit(
            "update_headcount",
            record_id,
            {"current": current, "required": required},
        )
        return item
