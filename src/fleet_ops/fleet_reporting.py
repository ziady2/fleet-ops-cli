"""Fleet-wide reporting and KPI dashboards."""

from .base_manager import BaseManager
from .exceptions import ValidationError
from .validators import sanitize_text


class FleetReportingManager(BaseManager):
    """Fleet-wide reporting and KPI dashboards."""

    COLLECTION_NAME = "fleet_reports"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"period", "report_type", "report_name"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("report_name", "")) > 200:
            raise ValidationError("report_name too long (max 200)")
        if len(data.get("report_type", "")) > 100:
            raise ValidationError("report_type too long (max 100)")
        if len(data.get("period", "")) > 50:
            raise ValidationError("period too long (max 50)")
        if len(data.get("generated_by", "")) > 200:
            raise ValidationError("generated_by too long (max 200)")

    def _allowed_fields(self) -> set:
        return {
            "accident_count",
            "driver_count",
            "generated_by",
            "insurance_cost",
            "maintenance_cost",
            "net_profit",
            "notes",
            "on_time_delivery_pct",
            "period",
            "report_name",
            "report_type",
            "tags",
            "toll_cost",
            "total_expenses",
            "total_fuel_cost",
            "total_fuel_gallons",
            "total_miles",
            "total_revenue",
            "utilization_rate",
            "vehicle_count",
            "violation_count",
        }

    def cost_per_mile_trend(self) -> dict:
        """Compute cost per mile trend."""

        items = self.list_unbound()
        by_period: dict[str, dict] = {}
        for item in items:
            period = item.get("period", "")
            miles = float(item.get("total_miles", 0))
            fuel = float(item.get("total_fuel_cost", 0))
            maint = float(item.get("maintenance_cost", 0))
            insurance = float(item.get("insurance_cost", 0))
            tolls = float(item.get("toll_cost", 0))
            if period and miles > 0:
                if period not in by_period:
                    by_period[period] = {"miles": 0.0, "fuel": 0.0, "maint": 0.0, "insurance": 0.0, "tolls": 0.0}
                by_period[period]["miles"] += miles
                by_period[period]["fuel"] += fuel
                by_period[period]["maint"] += maint
                by_period[period]["insurance"] += insurance
                by_period[period]["tolls"] += tolls
        trend: list[dict] = []
        for period in sorted(by_period.keys()):
            data = by_period[period]
            miles = data["miles"]
            total = data["fuel"] + data["maint"] + data["insurance"] + data["tolls"]
            trend.append(
                {
                    "period": period,
                    "total_miles": round(miles, 1),
                    "cost_per_mile": round(total / miles, 4) if miles > 0 else 0.0,
                    "fuel_per_mile": round(data["fuel"] / miles, 4) if miles > 0 else 0.0,
                    "maint_per_mile": round(data["maint"] / miles, 4) if miles > 0 else 0.0,
                }
            )
        return {"trend": trend, "periods_analyzed": len(trend)}

    def profitability_analysis(self) -> dict:
        """Compute profitability analysis."""

        items = self.list_unbound()
        total_revenue = 0.0
        total_expenses = 0.0
        by_period: dict[str, dict] = {}
        for item in items:
            revenue = float(item.get("total_revenue", 0))
            expenses = float(item.get("total_expenses", 0))
            period = item.get("period", "")
            total_revenue += revenue
            total_expenses += expenses
            if period:
                if period not in by_period:
                    by_period[period] = {"revenue": 0.0, "expenses": 0.0}
                by_period[period]["revenue"] += revenue
                by_period[period]["expenses"] += expenses
        net_profit = total_revenue - total_expenses
        margin = round(net_profit / total_revenue * 100, 2) if total_revenue > 0 else 0.0
        period_profits: list[dict] = []
        for period in sorted(by_period.keys()):
            data = by_period[period]
            p_profit = data["revenue"] - data["expenses"]
            period_profits.append(
                {
                    "period": period,
                    "revenue": round(data["revenue"], 2),
                    "expenses": round(data["expenses"], 2),
                    "profit": round(p_profit, 2),
                    "margin_pct": round(p_profit / data["revenue"] * 100, 2) if data["revenue"] > 0 else 0.0,
                }
            )
        return {
            "total_revenue": round(total_revenue, 2),
            "total_expenses": round(total_expenses, 2),
            "net_profit": round(net_profit, 2),
            "profit_margin_pct": margin,
            "profitable": net_profit > 0,
            "by_period": period_profits,
        }

    def fleet_efficiency_scorecard(self) -> dict:
        """Compute fleet efficiency scorecard."""

        items = self.list_unbound()
        if not items:
            return {"overall_score": 0, "metrics": {}}
        latest = max(items, key=lambda x: x.get("period", ""))
        utilization = float(latest.get("utilization_rate", 0))
        on_time = float(latest.get("on_time_delivery_pct", 0))
        accidents = int(latest.get("accident_count", 0))
        violations = int(latest.get("violation_count", 0))
        miles = float(latest.get("total_miles", 0))
        fuel_gallons = float(latest.get("total_fuel_gallons", 0))
        mpg = round(miles / fuel_gallons, 2) if fuel_gallons > 0 else 0.0
        safety_score = max(0, 100 - accidents * 10 - violations * 5)
        efficiency_score = round((utilization + on_time + safety_score + min(mpg * 10, 100)) / 4, 1)
        return {
            "period": latest.get("period", ""),
            "overall_score": efficiency_score,
            "metrics": {
                "utilization_rate": utilization,
                "on_time_delivery_pct": on_time,
                "safety_score": safety_score,
                "fuel_efficiency_mpg": mpg,
            },
            "grade": (
                "A"
                if efficiency_score >= 90
                else (
                    "B"
                    if efficiency_score >= 80
                    else "C" if efficiency_score >= 70 else "D" if efficiency_score >= 60 else "F"
                )
            ),
            "vehicle_count": int(latest.get("vehicle_count", 0)),
            "driver_count": int(latest.get("driver_count", 0)),
        }

    def expense_breakdown(self, period: str) -> dict:
        """Compute expense breakdown."""

        if not period:
            raise ValidationError("Period is required")
        items = self.list_unbound()
        period_items = [i for i in items if i.get("period") == period]
        fuel = sum(float(i.get("total_fuel_cost", 0)) for i in period_items)
        maint = sum(float(i.get("maintenance_cost", 0)) for i in period_items)
        insurance = sum(float(i.get("insurance_cost", 0)) for i in period_items)
        tolls = sum(float(i.get("toll_cost", 0)) for i in period_items)
        total = fuel + maint + insurance + tolls
        return {
            "period": period,
            "total_expenses": round(total, 2),
            "breakdown": {
                "fuel": {"amount": round(fuel, 2), "pct": round(fuel / total * 100, 1) if total > 0 else 0.0},
                "maintenance": {"amount": round(maint, 2), "pct": round(maint / total * 100, 1) if total > 0 else 0.0},
                "insurance": {
                    "amount": round(insurance, 2),
                    "pct": round(insurance / total * 100, 1) if total > 0 else 0.0,
                },
                "tolls": {"amount": round(tolls, 2), "pct": round(tolls / total * 100, 1) if total > 0 else 0.0},
            },
            "reports_in_period": len(period_items),
        }

    def generate_report(self, report_name: str, report_type: str, period: str, generated_by: str) -> dict:
        """Compute generate report."""

        if not report_name or len(report_name) > 200:
            raise ValidationError("Report name required (max 200 chars)")
        if not report_type or len(report_type) > 100:
            raise ValidationError("Report type required (max 100 chars)")
        if not period:
            raise ValidationError("Period is required")
        data = {
            "report_name": report_name,
            "report_type": report_type,
            "period": period,
            "generated_by": generated_by,
        }
        return self.create(data)
