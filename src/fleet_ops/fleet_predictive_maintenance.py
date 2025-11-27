"""Fleet domain module: FleetPredictiveMaintenanceManager.

Implements failure probability modeling using Weibull distribution,
remaining useful life estimation, maintenance cost optimization,
component reliability curves, and preventive vs corrective cost analysis.
"""

import math

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp


class FleetPredictiveMaintenanceManager(BaseManager):
    """Manager for predictive maintenance with Weibull reliability modeling."""

    COLLECTION_NAME = "fleet_predictive_maintenance"

    DEFAULT_WEIBULL_SHAPE = 2.5
    DEFAULT_WEIBULL_SCALE = 5000.0
    CONFIDENCE_LEVELS = [0.90, 0.95, 0.99]

    def _validate_data(self, data: dict) -> None:
        required = {
            "component_id",
            "component_type",
            "vehicle_id",
            "install_date",
            "operating_hours",
        }
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("component_id", "")) > 50:
            raise ValidationError("component_id too long (max 50)")
        if len(data.get("component_type", "")) > 100:
            raise ValidationError("component_type too long (max 100)")
        if len(data.get("vehicle_id", "")) > 50:
            raise ValidationError("vehicle_id too long (max 50)")
        if len(data.get("install_date", "")) > 30:
            raise ValidationError("install_date too long (max 30)")
        hours = data.get("operating_hours", 0)
        if not isinstance(hours, (int, float)) or hours < 0:
            raise ValidationError("operating_hours cannot be negative")
        if len(data.get("manufacturer", "")) > 100:
            raise ValidationError("manufacturer too long (max 100)")
        if len(data.get("part_number", "")) > 50:
            raise ValidationError("part_number too long (max 50)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")
        shape = data.get("weibull_shape")
        if shape is not None:
            if not isinstance(shape, (int, float)) or shape <= 0:
                raise ValidationError("weibull_shape must be positive")
        scale = data.get("weibull_scale")
        if scale is not None:
            if not isinstance(scale, (int, float)) or scale <= 0:
                raise ValidationError("weibull_scale must be positive")
        cost_prev = data.get("preventive_cost")
        if cost_prev is not None:
            if not isinstance(cost_prev, (int, float)) or cost_prev < 0:
                raise ValidationError("preventive_cost cannot be negative")
        cost_corr = data.get("corrective_cost")
        if cost_corr is not None:
            if not isinstance(cost_corr, (int, float)) or cost_corr < 0:
                raise ValidationError("corrective_cost cannot be negative")

    def _allowed_fields(self) -> set[str]:
        return {
            "component_id",
            "component_type",
            "vehicle_id",
            "install_date",
            "operating_hours",
            "weibull_shape",
            "weibull_scale",
            "preventive_cost",
            "corrective_cost",
            "downtime_cost_per_hour",
            "avg_repair_hours",
            "last_maintenance_date",
            "failure_history",
            "manufacturer",
            "part_number",
            "condition_score",
            "notes",
            "tags",
        }

    def _weibull_reliability(self, t: float, shape: float, scale: float) -> float:
        """Calculate Weibull reliability R(t) = exp(-(t/scale)^shape).

        R(t) is the probability that the component survives beyond time t.
        """
        if t < 0 or scale <= 0 or shape <= 0:
            return 0.0
        exponent = (t / scale) ** shape
        return math.exp(-exponent)

    def _weibull_failure_probability(self, t: float, shape: float, scale: float) -> float:
        """Calculate Weibull cumulative failure probability F(t) = 1 - R(t)."""
        return 1.0 - self._weibull_reliability(t, shape, scale)

    def _weibull_hazard_rate(self, t: float, shape: float, scale: float) -> float:
        """Calculate Weibull instantaneous hazard rate h(t) = (shape/scale)*(t/scale)^(shape-1).

        The hazard rate gives the instantaneous rate of failure at time t,
        conditional on survival to that time.
        """
        if t <= 0 or scale <= 0 or shape <= 0:
            return 0.0
        return (shape / scale) * ((t / scale) ** (shape - 1))

    def _weibull_pdf(self, t: float, shape: float, scale: float) -> float:
        """Calculate Weibull probability density function f(t).

        f(t) = (shape/scale) * (t/scale)^(shape-1) * exp(-(t/scale)^shape)
        """
        if t <= 0 or scale <= 0 or shape <= 0:
            return 0.0
        return self._weibull_hazard_rate(t, shape, scale) * self._weibull_reliability(t, shape, scale)

    def _weibull_mean_life(self, shape: float, scale: float) -> float:
        """Calculate Weibull mean time to failure (MTTF) = scale * Gamma(1 + 1/shape).

        Uses the Stirling approximation for the gamma function when shape > 0.
        """
        if shape <= 0 or scale <= 0:
            return 0.0
        return scale * math.gamma(1.0 + 1.0 / shape)

    def _weibull_median_life(self, shape: float, scale: float) -> float:
        """Calculate Weibull median life = scale * (ln(2))^(1/shape)."""
        if shape <= 0 or scale <= 0:
            return 0.0
        return scale * (math.log(2.0) ** (1.0 / shape))

    def _weibull_mode(self, shape: float, scale: float) -> float:
        """Calculate Weibull mode = scale * ((shape-1)/shape)^(1/shape) for shape>1."""
        if shape <= 1 or scale <= 0:
            return 0.0
        return scale * (((shape - 1.0) / shape) ** (1.0 / shape))

    def _weibull_variance(self, shape: float, scale: float) -> float:
        """Calculate Weibull variance = scale^2 * [Gamma(1+2/shape) - Gamma(1+1/shape)^2]."""
        if shape <= 0 or scale <= 0:
            return 0.0
        g1 = math.gamma(1.0 + 1.0 / shape)
        g2 = math.gamma(1.0 + 2.0 / shape)
        return (scale**2) * (g2 - g1**2)

    def _remaining_useful_life(
        self, current_hours: float, shape: float, scale: float, confidence: float = 0.90
    ) -> float:
        """Estimate remaining useful life (RUL) at given confidence level.

        Uses conditional reliability: given survival to current_hours,
        find additional time t_add such that R(current+t_add)/R(current) = 1-confidence.
        Solved as: t_add = scale * (-ln(1-confidence) + (current/scale)^shape)^(1/shape) - current
        """
        if shape <= 0 or scale <= 0 or confidence <= 0 or confidence >= 1:
            return 0.0
        if current_hours < 0:
            current_hours = 0
        r_current = self._weibull_reliability(current_hours, shape, scale)
        if r_current <= 0:
            return 0.0
        target_reliability = r_current * (1.0 - confidence)
        if target_reliability <= 0:
            return 0.0
        inner = -math.log(target_reliability)
        if inner < 0:
            return 0.0
        t_total = scale * (inner ** (1.0 / shape))
        rul = t_total - current_hours
        return max(0.0, rul)

    def _optimal_replacement_interval(
        self,
        shape: float,
        scale: float,
        preventive_cost: float,
        corrective_cost: float,
    ) -> dict:
        """Find the optimal preventive replacement interval that minimizes cost per unit time.

        Uses the age-replacement policy: minimize C(t) = Cp*R(t) + Cc*F(t) over interval [0, t].
        Cost rate = [Cp*R(t) + Cc*(1-R(t))] / integral_0^t R(u) du.

        Uses numerical search over candidate intervals.
        """
        if shape <= 0 or scale <= 0:
            return {"error": "Invalid Weibull parameters"}
        if preventive_cost < 0 or corrective_cost < 0:
            return {"error": "Costs cannot be negative"}
        if preventive_cost >= corrective_cost:
            return {
                "optimal_interval": float("inf"),
                "strategy": "run_to_failure",
                "reason": "Preventive cost >= corrective cost, run-to-failure is optimal",
                "cost_rate_rtf": (
                    corrective_cost / self._weibull_mean_life(shape, scale)
                    if self._weibull_mean_life(shape, scale) > 0
                    else 0
                ),
            }
        if shape <= 1.0:
            mttf = self._weibull_mean_life(shape, scale)
            return {
                "optimal_interval": float("inf"),
                "strategy": "run_to_failure",
                "reason": "shape <= 1 means constant or decreasing failure rate",
                "cost_rate_rtf": corrective_cost / mttf if mttf > 0 else 0,
            }
        best_interval = 0.0
        best_cost_rate = float("inf")
        num_steps = 500
        max_t = scale * 3.0
        step = max_t / num_steps
        for i in range(1, num_steps + 1):
            t = i * step
            r_t = self._weibull_reliability(t, shape, scale)
            f_t = 1.0 - r_t
            numerator = preventive_cost * r_t + corrective_cost * f_t
            integral_steps = 50
            dt = t / integral_steps
            integral = 0.0
            for j in range(integral_steps):
                u_left = j * dt
                u_right = (j + 1) * dt
                r_left = self._weibull_reliability(u_left, shape, scale)
                r_right = self._weibull_reliability(u_right, shape, scale)
                integral += (r_left + r_right) * dt / 2.0
            if integral <= 0:
                continue
            cost_rate = numerator / integral
            if cost_rate < best_cost_rate:
                best_cost_rate = cost_rate
                best_interval = t
        mttf = self._weibull_mean_life(shape, scale)
        rtf_cost_rate = corrective_cost / mttf if mttf > 0 else float("inf")
        savings_pct = ((rtf_cost_rate - best_cost_rate) / rtf_cost_rate * 100) if rtf_cost_rate > 0 else 0
        return {
            "optimal_interval_hours": round(best_interval, 1),
            "optimal_cost_rate_per_hour": round(best_cost_rate, 4),
            "run_to_failure_cost_rate": round(rtf_cost_rate, 4),
            "savings_vs_rtf_pct": round(savings_pct, 2),
            "strategy": "preventive_replacement",
            "reliability_at_replacement": round(self._weibull_reliability(best_interval, shape, scale), 4),
        }

    def calculate_failure_probability(self, record_id: str) -> dict:
        """Calculate comprehensive failure probability analysis for a component."""
        item = self.get(record_id)
        if not item:
            raise NotFoundError(f"Record {record_id} not found")
        hours = item.get("operating_hours", 0)
        shape = item.get("weibull_shape", self.DEFAULT_WEIBULL_SHAPE)
        scale = item.get("weibull_scale", self.DEFAULT_WEIBULL_SCALE)
        if not isinstance(hours, (int, float)):
            hours = 0
        if not isinstance(shape, (int, float)) or shape <= 0:
            shape = self.DEFAULT_WEIBULL_SHAPE
        if not isinstance(scale, (int, float)) or scale <= 0:
            scale = self.DEFAULT_WEIBULL_SCALE
        reliability = self._weibull_reliability(hours, shape, scale)
        failure_prob = self._weibull_failure_probability(hours, shape, scale)
        hazard = self._weibull_hazard_rate(hours, shape, scale)
        pdf_val = self._weibull_pdf(hours, shape, scale)
        mttf = self._weibull_mean_life(shape, scale)
        median_life = self._weibull_median_life(shape, scale)
        mode_life = self._weibull_mode(shape, scale)
        variance = self._weibull_variance(shape, scale)
        std_dev = math.sqrt(variance) if variance >= 0 else 0.0
        rul_estimates = {}
        for conf in self.CONFIDENCE_LEVELS:
            rul = self._remaining_useful_life(hours, shape, scale, conf)
            rul_estimates[f"rul_{int(conf * 100)}pct"] = round(rul, 1)
        risk_level = "low"
        if failure_prob > 0.7:
            risk_level = "critical"
        elif failure_prob > 0.5:
            risk_level = "high"
        elif failure_prob > 0.3:
            risk_level = "medium"
        life_consumed_pct = (hours / mttf * 100) if mttf > 0 else 100.0
        return {
            "record_id": record_id,
            "component_id": item.get("component_id", ""),
            "component_type": item.get("component_type", ""),
            "operating_hours": hours,
            "weibull_shape": shape,
            "weibull_scale": scale,
            "reliability": round(reliability, 6),
            "failure_probability": round(failure_prob, 6),
            "hazard_rate": round(hazard, 8),
            "probability_density": round(pdf_val, 8),
            "mean_time_to_failure": round(mttf, 1),
            "median_life": round(median_life, 1),
            "mode_life": round(mode_life, 1),
            "std_deviation": round(std_dev, 1),
            "life_consumed_pct": round(life_consumed_pct, 2),
            "risk_level": risk_level,
            **rul_estimates,
        }

    def generate_reliability_curve(self, record_id: str, num_points: int = 20) -> dict:
        """Generate a reliability curve R(t) over the component's expected life."""
        item = self.get(record_id)
        if not item:
            raise NotFoundError(f"Record {record_id} not found")
        shape = item.get("weibull_shape", self.DEFAULT_WEIBULL_SHAPE)
        scale = item.get("weibull_scale", self.DEFAULT_WEIBULL_SCALE)
        if not isinstance(shape, (int, float)) or shape <= 0:
            shape = self.DEFAULT_WEIBULL_SHAPE
        if not isinstance(scale, (int, float)) or scale <= 0:
            scale = self.DEFAULT_WEIBULL_SCALE
        if num_points < 5:
            num_points = 5
        if num_points > 100:
            num_points = 100
        max_t = scale * 2.5
        step = max_t / num_points
        curve_points = []
        for i in range(num_points + 1):
            t = i * step
            r = self._weibull_reliability(t, shape, scale)
            f = 1.0 - r
            h = self._weibull_hazard_rate(t, shape, scale)
            pdf_val = self._weibull_pdf(t, shape, scale)
            curve_points.append(
                {
                    "hours": round(t, 1),
                    "reliability": round(r, 6),
                    "failure_probability": round(f, 6),
                    "hazard_rate": round(h, 8),
                    "pdf": round(pdf_val, 8),
                }
            )
        bathtub_region = "wear_out"
        if shape < 1.0:
            bathtub_region = "infant_mortality"
        elif abs(shape - 1.0) < 0.1:
            bathtub_region = "random_failure"
        return {
            "record_id": record_id,
            "weibull_shape": shape,
            "weibull_scale": scale,
            "bathtub_region": bathtub_region,
            "num_points": num_points,
            "curve_points": curve_points,
        }

    def optimize_maintenance_schedule(self, record_id: str) -> dict:
        """Find optimal preventive replacement interval minimizing total cost."""
        item = self.get(record_id)
        if not item:
            raise NotFoundError(f"Record {record_id} not found")
        shape = item.get("weibull_shape", self.DEFAULT_WEIBULL_SHAPE)
        scale = item.get("weibull_scale", self.DEFAULT_WEIBULL_SCALE)
        prev_cost = item.get("preventive_cost", 500)
        corr_cost = item.get("corrective_cost", 2500)
        downtime_cost = item.get("downtime_cost_per_hour", 150)
        repair_hours = item.get("avg_repair_hours", 8)
        if not isinstance(shape, (int, float)) or shape <= 0:
            shape = self.DEFAULT_WEIBULL_SHAPE
        if not isinstance(scale, (int, float)) or scale <= 0:
            scale = self.DEFAULT_WEIBULL_SCALE
        if not isinstance(prev_cost, (int, float)):
            prev_cost = 500
        if not isinstance(corr_cost, (int, float)):
            corr_cost = 2500
        if not isinstance(downtime_cost, (int, float)):
            downtime_cost = 150
        if not isinstance(repair_hours, (int, float)):
            repair_hours = 8
        total_corrective = corr_cost + (downtime_cost * repair_hours)
        total_preventive = prev_cost + (downtime_cost * repair_hours * 0.3)
        optimal = self._optimal_replacement_interval(shape, scale, total_preventive, total_corrective)
        mttf = self._weibull_mean_life(shape, scale)
        annual_hours = 2000
        if mttf > 0:
            expected_failures_per_year = annual_hours / mttf
        else:
            expected_failures_per_year = 0
        rtf_annual_cost = expected_failures_per_year * total_corrective
        if isinstance(optimal.get("optimal_interval_hours"), (int, float)):
            opt_interval = optimal["optimal_interval_hours"]
            if opt_interval > 0:
                replacements_per_year = annual_hours / opt_interval
                pm_annual_cost = replacements_per_year * total_preventive
                residual_failure_rate = self._weibull_failure_probability(opt_interval, shape, scale)
                residual_failures = replacements_per_year * residual_failure_rate
                pm_annual_cost += residual_failures * total_corrective
            else:
                pm_annual_cost = rtf_annual_cost
        else:
            pm_annual_cost = rtf_annual_cost
        annual_savings = rtf_annual_cost - pm_annual_cost
        return {
            "record_id": record_id,
            "component_id": item.get("component_id", ""),
            "weibull_params": {"shape": shape, "scale": scale},
            "costs": {
                "preventive_total": round(total_preventive, 2),
                "corrective_total": round(total_corrective, 2),
                "downtime_per_hour": round(downtime_cost, 2),
            },
            "optimal_replacement": optimal,
            "annual_projection": {
                "operating_hours": annual_hours,
                "rtf_annual_cost": round(rtf_annual_cost, 2),
                "pm_annual_cost": round(pm_annual_cost, 2),
                "annual_savings": round(annual_savings, 2),
                "expected_failures_rtf": round(expected_failures_per_year, 2),
            },
            "mean_time_to_failure": round(mttf, 1),
        }

    def fleet_reliability_summary(self) -> dict:
        """Summarize reliability status across all tracked components."""
        items = self.list_unbound()
        if not items:
            return {"total_components": 0, "summary": "No components tracked"}
        risk_counts = {"critical": 0, "high": 0, "medium": 0, "low": 0}
        total_reliability = 0.0
        components_analyzed = 0
        critical_components = []
        total_rul_90 = 0.0
        for item in items:
            hours = item.get("operating_hours", 0)
            shape = item.get("weibull_shape", self.DEFAULT_WEIBULL_SHAPE)
            scale = item.get("weibull_scale", self.DEFAULT_WEIBULL_SCALE)
            if not isinstance(hours, (int, float)):
                continue
            if not isinstance(shape, (int, float)) or shape <= 0:
                shape = self.DEFAULT_WEIBULL_SHAPE
            if not isinstance(scale, (int, float)) or scale <= 0:
                scale = self.DEFAULT_WEIBULL_SCALE
            reliability = self._weibull_reliability(hours, shape, scale)
            failure_prob = 1.0 - reliability
            rul = self._remaining_useful_life(hours, shape, scale, 0.90)
            total_reliability += reliability
            total_rul_90 += rul
            components_analyzed += 1
            if failure_prob > 0.7:
                risk_counts["critical"] += 1
                critical_components.append(
                    {
                        "component_id": item.get("component_id", ""),
                        "vehicle_id": item.get("vehicle_id", ""),
                        "failure_probability": round(failure_prob, 4),
                        "operating_hours": hours,
                        "rul_90pct": round(rul, 1),
                    }
                )
            elif failure_prob > 0.5:
                risk_counts["high"] += 1
            elif failure_prob > 0.3:
                risk_counts["medium"] += 1
            else:
                risk_counts["low"] += 1
        avg_reliability = total_reliability / components_analyzed if components_analyzed > 0 else 0
        avg_rul = total_rul_90 / components_analyzed if components_analyzed > 0 else 0
        fleet_health = "excellent"
        if risk_counts["critical"] > 0:
            fleet_health = "critical"
        elif risk_counts["high"] > 0:
            fleet_health = "degraded"
        elif risk_counts["medium"] > components_analyzed * 0.3:
            fleet_health = "fair"
        elif avg_reliability > 0.8:
            fleet_health = "good"
        return {
            "total_components": len(items),
            "components_analyzed": components_analyzed,
            "fleet_health": fleet_health,
            "average_reliability": round(avg_reliability, 4),
            "average_rul_90pct_hours": round(avg_rul, 1),
            "risk_distribution": risk_counts,
            "critical_components": sorted(
                critical_components,
                key=lambda x: x["failure_probability"],
                reverse=True,
            ),
        }

    def compare_maintenance_strategies(self, record_id: str) -> dict:
        """Compare preventive vs corrective vs condition-based strategies."""
        item = self.get(record_id)
        if not item:
            raise NotFoundError(f"Record {record_id} not found")
        shape = item.get("weibull_shape", self.DEFAULT_WEIBULL_SHAPE)
        scale = item.get("weibull_scale", self.DEFAULT_WEIBULL_SCALE)
        prev_cost = item.get("preventive_cost", 500)
        corr_cost = item.get("corrective_cost", 2500)
        downtime_cost = item.get("downtime_cost_per_hour", 150)
        repair_hours = item.get("avg_repair_hours", 8)
        if not isinstance(shape, (int, float)) or shape <= 0:
            shape = self.DEFAULT_WEIBULL_SHAPE
        if not isinstance(scale, (int, float)) or scale <= 0:
            scale = self.DEFAULT_WEIBULL_SCALE
        if not isinstance(prev_cost, (int, float)):
            prev_cost = 500
        if not isinstance(corr_cost, (int, float)):
            corr_cost = 2500
        if not isinstance(downtime_cost, (int, float)):
            downtime_cost = 150
        if not isinstance(repair_hours, (int, float)):
            repair_hours = 8
        downtime_total = downtime_cost * repair_hours
        total_corrective = corr_cost + downtime_total
        total_preventive = prev_cost + (downtime_total * 0.3)
        mttf = self._weibull_mean_life(shape, scale)
        annual_hours = 2000
        failures_per_year = annual_hours / mttf if mttf > 0 else 0
        corrective_annual = failures_per_year * total_corrective
        corrective_availability = 1.0 - (failures_per_year * repair_hours / annual_hours) if annual_hours > 0 else 0
        optimal = self._optimal_replacement_interval(shape, scale, total_preventive, total_corrective)
        opt_interval = optimal.get("optimal_interval_hours", mttf)
        if not isinstance(opt_interval, (int, float)) or opt_interval <= 0:
            opt_interval = mttf if mttf > 0 else annual_hours
        pm_replacements = annual_hours / opt_interval if opt_interval > 0 else 0
        pm_annual = pm_replacements * total_preventive
        residual_fail = self._weibull_failure_probability(opt_interval, shape, scale)
        pm_annual += pm_replacements * residual_fail * total_corrective
        pm_downtime_hours = pm_replacements * repair_hours * 0.3
        pm_availability = 1.0 - (pm_downtime_hours / annual_hours) if annual_hours > 0 else 0
        cbm_monitoring_cost = 200
        cbm_inspection_interval = opt_interval * 0.4
        cbm_inspections = annual_hours / cbm_inspection_interval if cbm_inspection_interval > 0 else 0
        cbm_replacement_cost = total_preventive * 0.8
        cbm_annual = cbm_inspections * cbm_monitoring_cost + pm_replacements * 0.9 * cbm_replacement_cost
        cbm_availability = min(1.0, pm_availability * 1.02)
        strategies = [
            {
                "strategy": "run_to_failure",
                "annual_cost": round(corrective_annual, 2),
                "availability": round(corrective_availability, 4),
                "risk_level": "high",
                "pros": "No maintenance overhead",
                "cons": "Unpredictable failures, high downtime",
            },
            {
                "strategy": "preventive_time_based",
                "annual_cost": round(pm_annual, 2),
                "availability": round(pm_availability, 4),
                "risk_level": "low",
                "replacement_interval_hours": round(opt_interval, 1),
                "pros": "Predictable scheduling, reduced failures",
                "cons": "May replace still-good components",
            },
            {
                "strategy": "condition_based",
                "annual_cost": round(cbm_annual, 2),
                "availability": round(cbm_availability, 4),
                "risk_level": "very_low",
                "inspection_interval_hours": round(cbm_inspection_interval, 1),
                "pros": "Optimal component utilization, lowest risk",
                "cons": "Requires monitoring infrastructure",
            },
        ]
        strategies.sort(key=lambda x: x["annual_cost"])
        recommended = strategies[0]["strategy"]
        return {
            "record_id": record_id,
            "component_id": item.get("component_id", ""),
            "weibull_params": {"shape": shape, "scale": scale},
            "strategies": strategies,
            "recommended_strategy": recommended,
            "mean_time_to_failure": round(mttf, 1),
        }

    def update_operating_hours(self, record_id: str, hours: float) -> dict:
        """Update operating hours for a component."""
        if hours < 0:
            raise ValidationError("Operating hours cannot be negative")
        with self._guarded_write("update_operating_hours", record_id) as items:
            item = next((i for i in items if i["id"] == record_id), None)
            if not item:
                raise NotFoundError(f"Record {record_id} not found")
            item["operating_hours"] = hours
            item["updated_at"] = current_timestamp()
        self._audit("update_operating_hours", record_id, {"operating_hours": hours})
        return item

    def spare_parts_demand_forecast(self, lead_time_days: int = 14, service_level: float = 0.95) -> list[dict]:
        """Forecast spare parts demand using Poisson distribution and safety stock.

        For each component type, estimates expected failures during lead time
        using fleet-wide failure rates, then calculates reorder point and
        safety stock using the inverse Poisson CDF approximation.
        """
        items = self.list_unbound()
        if not items:
            return []
        if lead_time_days < 1:
            lead_time_days = 1
        if service_level <= 0 or service_level >= 1:
            service_level = 0.95
        type_groups: dict[str, list[dict]] = {}
        for item in items:
            ctype = item.get("component_type", "unknown")
            if ctype not in type_groups:
                type_groups[ctype] = []
            type_groups[ctype].append(item)
        z_scores = {0.90: 1.282, 0.95: 1.645, 0.99: 2.326}
        z = z_scores.get(service_level)
        if z is None:
            z = 1.645
        forecasts = []
        for ctype, components in type_groups.items():
            total_hours = 0.0
            total_failures = 0
            for comp in components:
                hours = comp.get("operating_hours", 0)
                if isinstance(hours, (int, float)):
                    total_hours += hours
                history = comp.get("failure_history", [])
                if isinstance(history, list):
                    total_failures += len(history)
            if total_hours <= 0:
                continue
            failure_rate_per_hour = total_failures / total_hours
            daily_operating_hours = 16
            lambda_lead = failure_rate_per_hour * daily_operating_hours * lead_time_days * len(components)
            safety_stock = z * math.sqrt(lambda_lead) if lambda_lead > 0 else 0
            reorder_point = lambda_lead + safety_stock
            annual_demand = failure_rate_per_hour * daily_operating_hours * 365 * len(components)
            forecasts.append(
                {
                    "component_type": ctype,
                    "fleet_count": len(components),
                    "total_observed_failures": total_failures,
                    "failure_rate_per_hour": round(failure_rate_per_hour, 8),
                    "expected_failures_lead_time": round(lambda_lead, 2),
                    "safety_stock": round(safety_stock, 1),
                    "reorder_point": math.ceil(reorder_point),
                    "annual_demand_estimate": round(annual_demand, 1),
                    "lead_time_days": lead_time_days,
                    "service_level": service_level,
                }
            )
        forecasts.sort(key=lambda x: x["annual_demand_estimate"], reverse=True)
        return forecasts

    def record_failure(self, record_id: str, failure_mode: str, repair_cost: float) -> dict:
        """Record a component failure event."""
        if not failure_mode or len(failure_mode) > 200:
            raise ValidationError("failure_mode required and max 200 chars")
        if repair_cost < 0:
            raise ValidationError("repair_cost cannot be negative")
        with self._guarded_write("record_failure", record_id) as items:
            item = next((i for i in items if i["id"] == record_id), None)
            if not item:
                raise NotFoundError(f"Record {record_id} not found")
            history = item.get("failure_history", [])
            if not isinstance(history, list):
                history = []
            history.append(
                {
                    "timestamp": current_timestamp(),
                    "failure_mode": failure_mode,
                    "repair_cost": repair_cost,
                    "operating_hours_at_failure": item.get("operating_hours", 0),
                }
            )
            item["failure_history"] = history
            item["updated_at"] = current_timestamp()
        self._audit(
            "record_failure",
            record_id,
            {
                "failure_mode": failure_mode,
                "repair_cost": repair_cost,
            },
        )
        return item
