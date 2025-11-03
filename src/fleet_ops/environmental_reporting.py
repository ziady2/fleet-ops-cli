"""Environmental impact reporting and emissions tracking."""

from .base_manager import BaseManager
from .exceptions import ValidationError
from .validators import sanitize_text


class EnvironmentalReportingManager(BaseManager):
    """Environmental impact reporting and emissions tracking."""

    COLLECTION_NAME = "environmental_reports"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"reporting_period", "vehicle_id", "report_type"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("report_type", "")) > 100:
            raise ValidationError("report_type too long (max 100)")
        if len(data.get("reporting_period", "")) > 50:
            raise ValidationError("reporting_period too long (max 50)")
        if len(data.get("vehicle_id", "")) > 100:
            raise ValidationError("vehicle_id too long (max 100)")
        if len(data.get("inspector_name", "")) > 200:
            raise ValidationError("inspector_name too long (max 200)")

    def _allowed_fields(self) -> set:
        return {
            "carbon_offset_credits",
            "co2_emissions_kg",
            "cold_start_count",
            "def_consumed_liters",
            "distance_km",
            "emission_standard",
            "fuel_consumed_liters",
            "fuel_type",
            "idle_hours",
            "inspector_name",
            "notes",
            "nox_emissions_g",
            "pm_emissions_g",
            "report_type",
            "reporting_period",
            "tags",
            "test_date",
            "test_result",
            "vehicle_id",
        }

    def carbon_footprint_summary(self) -> dict:
        """Compute carbon footprint summary."""

        items = self.list_unbound()
        total_co2 = 0.0
        total_distance = 0.0
        total_fuel = 0.0
        by_vehicle: dict[str, float] = {}
        by_fuel_type: dict[str, float] = {}
        for item in items:
            co2 = float(item.get("co2_emissions_kg", 0))
            dist = float(item.get("distance_km", 0))
            fuel = float(item.get("fuel_consumed_liters", 0))
            vid = item.get("vehicle_id", "")
            ftype = item.get("fuel_type", "unknown")
            total_co2 += co2
            total_distance += dist
            total_fuel += fuel
            by_vehicle[vid] = by_vehicle.get(vid, 0) + co2
            by_fuel_type[ftype] = by_fuel_type.get(ftype, 0) + co2
        co2_per_km = round(total_co2 / total_distance * 1000, 2) if total_distance > 0 else 0.0
        co2_per_liter = round(total_co2 / total_fuel, 2) if total_fuel > 0 else 0.0
        worst_vehicles = sorted(by_vehicle.items(), key=lambda x: x[1], reverse=True)[:5]
        return {
            "total_co2_kg": round(total_co2, 2),
            "total_co2_tonnes": round(total_co2 / 1000, 3),
            "total_distance_km": round(total_distance, 1),
            "total_fuel_liters": round(total_fuel, 1),
            "co2_grams_per_km": co2_per_km,
            "co2_kg_per_liter": co2_per_liter,
            "by_fuel_type": {k: round(v, 2) for k, v in by_fuel_type.items()},
            "worst_emitting_vehicles": [{"vehicle_id": v, "co2_kg": round(c, 2)} for v, c in worst_vehicles],
        }

    def emission_standard_compliance(self) -> dict:
        """Compute emission standard compliance."""

        items = self.list_unbound()
        by_standard: dict[str, dict] = {}
        passed_total = 0
        failed_total = 0
        for item in items:
            standard = item.get("emission_standard", "unspecified")
            result = item.get("test_result", "")
            if standard not in by_standard:
                by_standard[standard] = {"total": 0, "passed": 0, "failed": 0}
            by_standard[standard]["total"] += 1
            if result == "passed":
                by_standard[standard]["passed"] += 1
                passed_total += 1
            elif result == "failed":
                by_standard[standard]["failed"] += 1
                failed_total += 1
        for data in by_standard.values():
            total = data["total"]
            data["pass_rate"] = round(data["passed"] / total * 100, 1) if total > 0 else 0.0
        overall_rate = (
            round(passed_total / (passed_total + failed_total) * 100, 1) if (passed_total + failed_total) > 0 else 0.0
        )
        return {
            "overall_pass_rate": overall_rate,
            "total_tested": passed_total + failed_total,
            "passed": passed_total,
            "failed": failed_total,
            "by_standard": by_standard,
        }

    def idle_emissions_analysis(self) -> dict:
        """Compute idle emissions analysis."""

        items = self.list_unbound()
        total_idle_hours = 0.0
        total_co2 = 0.0
        total_distance = 0.0
        vehicles_with_excessive_idle: list[dict] = []
        idle_emission_factor = 2.5
        for item in items:
            idle = float(item.get("idle_hours", 0))
            co2 = float(item.get("co2_emissions_kg", 0))
            dist = float(item.get("distance_km", 0))
            total_idle_hours += idle
            total_co2 += co2
            total_distance += dist
            if dist > 0:
                idle_ratio = idle / (dist / 60)
                if idle_ratio > 0.3:
                    vehicles_with_excessive_idle.append(
                        {
                            "vehicle_id": item.get("vehicle_id", ""),
                            "idle_hours": idle,
                            "idle_ratio": round(idle_ratio, 3),
                            "estimated_idle_co2": round(idle * idle_emission_factor, 2),
                        }
                    )
        estimated_idle_co2 = round(total_idle_hours * idle_emission_factor, 2)
        idle_pct_of_total = round(estimated_idle_co2 / total_co2 * 100, 1) if total_co2 > 0 else 0.0
        return {
            "total_idle_hours": round(total_idle_hours, 1),
            "estimated_idle_co2_kg": estimated_idle_co2,
            "idle_pct_of_total_emissions": idle_pct_of_total,
            "potential_savings_kg": round(estimated_idle_co2 * 0.4, 2),
            "vehicles_with_excessive_idle": len(vehicles_with_excessive_idle),
            "top_offenders": sorted(vehicles_with_excessive_idle, key=lambda x: x["idle_hours"], reverse=True)[:5],
        }

    def carbon_offset_balance(self) -> dict:
        """Compute carbon offset balance."""

        items = self.list_unbound()
        total_co2 = 0.0
        total_offsets = 0.0
        by_period: dict[str, dict] = {}
        for item in items:
            co2 = float(item.get("co2_emissions_kg", 0))
            offsets = float(item.get("carbon_offset_credits", 0))
            period = item.get("reporting_period", "unknown")
            total_co2 += co2
            total_offsets += offsets
            if period not in by_period:
                by_period[period] = {"emissions": 0.0, "offsets": 0.0}
            by_period[period]["emissions"] += co2
            by_period[period]["offsets"] += offsets
        net_emissions = total_co2 - total_offsets
        offset_coverage = round(total_offsets / total_co2 * 100, 1) if total_co2 > 0 else 0.0
        for data in by_period.values():
            data["net"] = round(data["emissions"] - data["offsets"], 2)
            data["coverage_pct"] = round(data["offsets"] / data["emissions"] * 100, 1) if data["emissions"] > 0 else 0.0
        return {
            "total_emissions_kg": round(total_co2, 2),
            "total_offsets_kg": round(total_offsets, 2),
            "net_emissions_kg": round(net_emissions, 2),
            "offset_coverage_pct": offset_coverage,
            "carbon_neutral": net_emissions <= 0,
            "by_period": by_period,
        }

    def def_consumption_report(self) -> dict:
        """Compute def consumption report."""

        items = self.list_unbound()
        total_def = 0.0
        total_fuel = 0.0
        by_vehicle: dict[str, dict] = {}
        for item in items:
            def_l = float(item.get("def_consumed_liters", 0))
            fuel_l = float(item.get("fuel_consumed_liters", 0))
            vid = item.get("vehicle_id", "")
            total_def += def_l
            total_fuel += fuel_l
            if vid not in by_vehicle:
                by_vehicle[vid] = {"def": 0.0, "fuel": 0.0}
            by_vehicle[vid]["def"] += def_l
            by_vehicle[vid]["fuel"] += fuel_l
        def_ratio = round(total_def / total_fuel * 100, 2) if total_fuel > 0 else 0.0
        anomalies: list[dict] = []
        for vid, data in by_vehicle.items():
            if data["fuel"] > 0:
                ratio = data["def"] / data["fuel"] * 100
                if ratio < 2.0 or ratio > 8.0:
                    anomalies.append(
                        {
                            "vehicle_id": vid,
                            "def_ratio_pct": round(ratio, 2),
                            "flag": "low" if ratio < 2.0 else "high",
                        }
                    )
        return {
            "total_def_liters": round(total_def, 2),
            "total_fuel_liters": round(total_fuel, 2),
            "avg_def_ratio_pct": def_ratio,
            "normal_range": "2-6%",
            "anomalies": anomalies,
            "vehicles_tracked": len(by_vehicle),
        }
