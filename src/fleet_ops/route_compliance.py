"""Route compliance and regulatory adherence tracking."""

from .base_manager import BaseManager
from .exceptions import ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class RouteComplianceManager(BaseManager):
    """Route compliance and regulatory adherence tracking."""

    COLLECTION_NAME = "route_compliance"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"check_date", "compliance_type", "route_id"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("route_id", "")) > 100:
            raise ValidationError("route_id too long (max 100)")
        if len(data.get("compliance_type", "")) > 100:
            raise ValidationError("compliance_type too long (max 100)")
        if len(data.get("vehicle_id", "")) > 100:
            raise ValidationError("vehicle_id too long (max 100)")
        if len(data.get("road_condition_assessment", "")) > 500:
            raise ValidationError("road_condition_assessment too long (max 500)")

    def _allowed_fields(self) -> set:
        return {
            "border_crossing_compliant",
            "bridge_height_verified",
            "check_date",
            "compliance_score",
            "compliance_type",
            "detour_required",
            "driver_id",
            "environmental_zone_compliant",
            "hazmat_route_compliant",
            "hours_of_service_compliant",
            "notes",
            "residential_restrictions_met",
            "rest_stop_violations",
            "road_condition_assessment",
            "route_id",
            "school_zone_violations",
            "speed_limit_violations",
            "tags",
            "toll_compliance",
            "vehicle_id",
            "weight_limit_compliant",
        }

    def overall_compliance_score(self) -> dict:
        """Calculate overall route compliance score."""
        items = self.list_unbound()
        compliance_fields = [
            "hours_of_service_compliant",
            "weight_limit_compliant",
            "hazmat_route_compliant",
            "border_crossing_compliant",
            "toll_compliance",
            "environmental_zone_compliant",
            "residential_restrictions_met",
            "bridge_height_verified",
        ]
        total_checks = 0
        total_compliant = 0
        by_field: dict[str, dict] = {}
        for field in compliance_fields:
            by_field[field] = {"checked": 0, "compliant": 0}
        for item in items:
            for field in compliance_fields:
                val = item.get(field)
                if val is not None:
                    by_field[field]["checked"] += 1
                    total_checks += 1
                    if val:
                        by_field[field]["compliant"] += 1
                        total_compliant += 1
        field_rates: dict[str, float] = {}
        for field, data in by_field.items():
            if data["checked"] > 0:
                field_rates[field] = round(data["compliant"] / data["checked"] * 100, 1)
        overall = round(total_compliant / total_checks * 100, 1) if total_checks > 0 else 0.0
        worst_field = min(field_rates, key=lambda k: field_rates[k]) if field_rates else ""
        return {
            "overall_compliance_pct": overall,
            "total_checks": total_checks,
            "total_compliant": total_compliant,
            "field_compliance_rates": field_rates,
            "weakest_area": worst_field,
            "routes_checked": len(items),
        }

    def violation_analysis(self) -> dict:
        """Analyze violations by type, route, and driver."""
        items = self.list_unbound()
        total_speed = 0
        total_rest = 0
        total_school = 0
        by_route: dict[str, int] = {}
        by_driver: dict[str, int] = {}
        for item in items:
            speed = int(item.get("speed_limit_violations", 0))
            rest = int(item.get("rest_stop_violations", 0))
            school = int(item.get("school_zone_violations", 0))
            total_speed += speed
            total_rest += rest
            total_school += school
            total_v = speed + rest + school
            rid = item.get("route_id", "")
            did = item.get("driver_id", "")
            if rid:
                by_route[rid] = by_route.get(rid, 0) + total_v
            if did:
                by_driver[did] = by_driver.get(did, 0) + total_v
        worst_routes = sorted(
            by_route.items(),
            key=lambda x: x[1],
            reverse=True,
        )[:5]
        worst_drivers = sorted(
            by_driver.items(),
            key=lambda x: x[1],
            reverse=True,
        )[:5]
        return {
            "total_violations": (total_speed + total_rest + total_school),
            "speed_violations": total_speed,
            "rest_stop_violations": total_rest,
            "school_zone_violations": total_school,
            "worst_routes": [{"route_id": r, "violations": v} for r, v in worst_routes],
            "worst_drivers": [{"driver_id": d, "violations": v} for d, v in worst_drivers],
        }

    def hazmat_compliance_report(self) -> dict:
        """Generate hazmat route compliance report."""
        items = self.list_unbound()
        hazmat_checks = [i for i in items if i.get("hazmat_route_compliant") is not None]
        compliant = sum(1 for i in hazmat_checks if i.get("hazmat_route_compliant"))
        non_compliant = len(hazmat_checks) - compliant
        by_route: dict[str, dict] = {}
        for item in hazmat_checks:
            rid = item.get("route_id", "")
            if rid not in by_route:
                by_route[rid] = {
                    "checks": 0,
                    "compliant": 0,
                }
            by_route[rid]["checks"] += 1
            if item.get("hazmat_route_compliant"):
                by_route[rid]["compliant"] += 1
        route_rates: list[dict] = []
        for rid, data in by_route.items():
            route_rates.append(
                {
                    "route_id": rid,
                    "checks": data["checks"],
                    "compliance_rate": round(
                        data["compliant"] / data["checks"] * 100,
                        1,
                    ),
                }
            )
        route_rates.sort(key=lambda x: x["compliance_rate"])
        return {
            "total_hazmat_checks": len(hazmat_checks),
            "compliant": compliant,
            "non_compliant": non_compliant,
            "compliance_rate": (
                round(
                    compliant / len(hazmat_checks) * 100,
                    1,
                )
                if hazmat_checks
                else 0.0
            ),
            "by_route": route_rates,
        }

    def detour_impact(self) -> dict:
        """Analyze impact of route detours."""
        items = self.list_unbound()
        detour_count = sum(1 for i in items if i.get("detour_required"))
        total = len(items)
        detour_rate = round(detour_count / total * 100, 1) if total > 0 else 0.0
        by_reason: dict[str, int] = {}
        for item in items:
            if item.get("detour_required"):
                condition = item.get("road_condition_assessment", "unknown")
                by_reason[condition] = by_reason.get(condition, 0) + 1
        return {
            "total_routes_checked": total,
            "detours_required": detour_count,
            "detour_rate_pct": detour_rate,
            "by_road_condition": by_reason,
        }

    def record_check(
        self,
        route_id: str,
        compliance_type: str,
        score: float,
    ) -> dict:
        """Record a new compliance check for a route."""
        if not route_id or len(route_id) > 100:
            raise ValidationError("Route ID required (max 100 chars)")
        if not compliance_type:
            raise ValidationError("Compliance type is required")
        if score < 0 or score > 100:
            raise ValidationError("Score must be between 0 and 100")
        return self.create(
            {
                "route_id": route_id,
                "compliance_type": compliance_type,
                "check_date": current_timestamp(),
                "compliance_score": score,
            }
        )
