"""Financial analysis mixin: ratios, variance, trends, period comparison."""

from .exceptions import NotFoundError, ValidationError


class FinancialAnalysisMixin:
    """Mixin providing advanced financial analysis methods.

    Requires the host class to implement get(), list_unbound().
    """

    def compute_financial_ratios(self, report_id: str) -> dict:
        """Compute comprehensive financial ratios for the fleet."""
        item = self.get(report_id)  # type: ignore[attr-defined]
        if not item:
            raise NotFoundError(f"Report {report_id} not found")
        revenue = item.get("total_revenue", 0)
        expenses = item.get("total_expenses", 0)
        assets = item.get("total_assets", 0)
        liabilities = item.get("total_liabilities", 0)
        fleet_value = item.get("fleet_asset_value", 0)
        cash = item.get("cash_on_hand", 0)
        ar = item.get("accounts_receivable", 0)
        ap = item.get("accounts_payable", 0)
        for name in [
            "revenue",
            "expenses",
            "assets",
            "liabilities",
            "fleet_value",
            "cash",
            "ar",
            "ap",
        ]:
            val = locals()[name]
            if not isinstance(val, (int, float)):
                locals()[name] = 0
        if not isinstance(revenue, (int, float)):
            revenue = 0
        if not isinstance(expenses, (int, float)):
            expenses = 0
        if not isinstance(assets, (int, float)):
            assets = 0
        if not isinstance(liabilities, (int, float)):
            liabilities = 0
        if not isinstance(fleet_value, (int, float)):
            fleet_value = 0
        if not isinstance(cash, (int, float)):
            cash = 0
        if not isinstance(ar, (int, float)):
            ar = 0
        if not isinstance(ap, (int, float)):
            ap = 0
        net_income = revenue - expenses
        equity = assets - liabilities
        profitability = {
            "net_profit_margin": round((net_income / revenue * 100) if revenue > 0 else 0, 2),
            "return_on_assets": round((net_income / assets * 100) if assets > 0 else 0, 2),
            "return_on_equity": round((net_income / equity * 100) if equity > 0 else 0, 2),
            "operating_ratio": round((expenses / revenue * 100) if revenue > 0 else 0, 2),
            "asset_turnover": round(revenue / assets if assets > 0 else 0, 4),
        }
        liquidity = {
            "current_ratio": round((cash + ar) / ap if ap > 0 else 0, 4),
            "quick_ratio": round(cash / ap if ap > 0 else 0, 4),
            "cash_ratio": round(cash / liabilities if liabilities > 0 else 0, 4),
        }
        leverage = {
            "debt_to_equity": round(liabilities / equity if equity > 0 else 0, 4),
            "debt_to_assets": round(liabilities / assets if assets > 0 else 0, 4),
            "equity_multiplier": round(assets / equity if equity > 0 else 0, 4),
        }
        efficiency: dict[str, float] = {}
        days_in_period = 365
        if revenue > 0:
            avg_daily_revenue = revenue / days_in_period
            if avg_daily_revenue > 0:
                efficiency["days_sales_outstanding"] = round(ar / avg_daily_revenue, 1)
        if expenses > 0:
            avg_daily_cost = expenses / days_in_period
            if avg_daily_cost > 0:
                efficiency["days_payable_outstanding"] = round(ap / avg_daily_cost, 1)
        if fleet_value > 0 and revenue > 0:
            efficiency["fleet_utilization_ratio"] = round(revenue / fleet_value, 4)
            efficiency["revenue_per_asset_dollar"] = round(revenue / fleet_value, 4)
        dupont_npm = net_income / revenue if revenue > 0 else 0
        dupont_at = revenue / assets if assets > 0 else 0
        dupont_em = assets / equity if equity > 0 else 0
        dupont_roe = dupont_npm * dupont_at * dupont_em * 100
        return {
            "report_id": report_id,
            "profitability_ratios": profitability,
            "liquidity_ratios": liquidity,
            "leverage_ratios": leverage,
            "efficiency_ratios": efficiency,
            "dupont_analysis": {
                "net_profit_margin": round(dupont_npm, 4),
                "asset_turnover": round(dupont_at, 4),
                "equity_multiplier": round(dupont_em, 4),
                "return_on_equity_pct": round(dupont_roe, 2),
            },
        }

    def compare_periods(self) -> list[dict]:
        """Compare financial performance across all reporting periods."""
        items = self.list_unbound()  # type: ignore[attr-defined]
        if not items:
            return []
        comparisons = []
        for item in items:
            revenue = item.get("total_revenue", 0)
            expenses = item.get("total_expenses", 0)
            if not isinstance(revenue, (int, float)):
                continue
            if not isinstance(expenses, (int, float)):
                expenses = 0
            net_income = revenue - expenses
            margin = (net_income / revenue * 100) if revenue > 0 else 0
            op_ratio = (expenses / revenue * 100) if revenue > 0 else 0
            comparisons.append(
                {
                    "report_id": item["id"],
                    "report_name": item.get("report_name", ""),
                    "period_start": item.get("period_start", ""),
                    "total_revenue": round(revenue, 2),
                    "total_expenses": round(expenses, 2),
                    "net_income": round(net_income, 2),
                    "profit_margin_pct": round(margin, 2),
                    "operating_ratio_pct": round(op_ratio, 2),
                }
            )
        comparisons.sort(key=lambda x: x["period_start"])
        if len(comparisons) >= 2:
            for i in range(1, len(comparisons)):
                prev_rev = comparisons[i - 1]["total_revenue"]
                curr_rev = comparisons[i]["total_revenue"]
                if prev_rev > 0:
                    comparisons[i]["revenue_growth_pct"] = round((curr_rev - prev_rev) / prev_rev * 100, 2)
        return comparisons

    def variance_analysis(self, report_id: str, budget: dict) -> dict:
        """Compare actual financials against budget with variance calculations."""
        item = self.get(report_id)  # type: ignore[attr-defined]
        if not item:
            raise NotFoundError(f"Report {report_id} not found")
        if not isinstance(budget, dict):
            raise ValidationError("budget must be a dict of category: amount")
        expense_field_map = {
            "fuel": "fuel_cost",
            "maintenance": "maintenance_cost",
            "insurance": "insurance_cost",
            "depreciation": "depreciation_cost",
            "labor": "labor_cost",
            "tolls": "toll_cost",
            "licensing": "licensing_cost",
            "leasing": "leasing_cost",
            "admin": "admin_cost",
            "other": "other_cost",
        }
        variances = []
        total_budget = 0.0
        total_actual = 0.0
        total_variance = 0.0
        for category, field in expense_field_map.items():
            budgeted = budget.get(category, 0)
            if not isinstance(budgeted, (int, float)):
                budgeted = 0
            actual = item.get(field, 0)
            if not isinstance(actual, (int, float)):
                actual = 0
            variance = budgeted - actual
            variance_pct = (variance / budgeted * 100) if budgeted > 0 else 0
            status = "on_budget"
            if variance_pct < -10:
                status = "over_budget"
            elif variance_pct > 10:
                status = "under_budget"
            total_budget += budgeted
            total_actual += actual
            total_variance += variance
            variances.append(
                {
                    "category": category,
                    "budgeted": round(budgeted, 2),
                    "actual": round(actual, 2),
                    "variance": round(variance, 2),
                    "variance_pct": round(variance_pct, 2),
                    "status": status,
                }
            )
        budget_rev = budget.get("revenue", 0)
        if not isinstance(budget_rev, (int, float)):
            budget_rev = 0
        actual_rev = item.get("total_revenue", 0)
        if not isinstance(actual_rev, (int, float)):
            actual_rev = 0
        rev_variance = actual_rev - budget_rev
        rev_variance_pct = (rev_variance / budget_rev * 100) if budget_rev > 0 else 0
        overall_variance_pct = (total_variance / total_budget * 100) if total_budget > 0 else 0
        return {
            "report_id": report_id,
            "revenue_variance": {
                "budgeted": round(budget_rev, 2),
                "actual": round(actual_rev, 2),
                "variance": round(rev_variance, 2),
                "variance_pct": round(rev_variance_pct, 2),
            },
            "expense_variances": variances,
            "totals": {
                "total_budgeted": round(total_budget, 2),
                "total_actual": round(total_actual, 2),
                "total_variance": round(total_variance, 2),
                "overall_variance_pct": round(overall_variance_pct, 2),
            },
        }

    def trend_analysis(self) -> dict:
        """Compute 3-period moving average on revenue, expenses, and margin."""
        items = self.list_unbound()  # type: ignore[attr-defined]
        if len(items) < 2:
            return {"error": "Need at least 2 periods for trend analysis"}
        sorted_items = sorted(items, key=lambda x: x.get("period_start", ""))
        periods = []
        for item in sorted_items:
            rev = item.get("total_revenue", 0)
            exp = item.get("total_expenses", 0)
            if not isinstance(rev, (int, float)):
                rev = 0
            if not isinstance(exp, (int, float)):
                exp = 0
            margin = (rev - exp) / rev * 100 if rev > 0 else 0
            periods.append(
                {
                    "report_id": item["id"],
                    "period_start": item.get("period_start", ""),
                    "revenue": round(rev, 2),
                    "expenses": round(exp, 2),
                    "net_income": round(rev - exp, 2),
                    "margin_pct": round(margin, 2),
                }
            )
        window = 3
        for i in range(len(periods)):
            start = max(0, i - window + 1)
            subset = periods[start : i + 1]
            avg_rev = sum(p["revenue"] for p in subset) / len(subset)
            avg_exp = sum(p["expenses"] for p in subset) / len(subset)
            avg_margin = sum(p["margin_pct"] for p in subset) / len(subset)
            periods[i]["ma3_revenue"] = round(avg_rev, 2)
            periods[i]["ma3_expenses"] = round(avg_exp, 2)
            periods[i]["ma3_margin_pct"] = round(avg_margin, 2)
        revenues = [p["revenue"] for p in periods]
        if len(revenues) >= 2 and revenues[0] > 0:
            total_growth = (revenues[-1] - revenues[0]) / revenues[0] * 100
            cagr_periods = len(revenues) - 1
            if revenues[-1] > 0 and revenues[0] > 0 and cagr_periods > 0:
                cagr = ((revenues[-1] / revenues[0]) ** (1 / cagr_periods) - 1) * 100
            else:
                cagr = 0
        else:
            total_growth = 0
            cagr = 0
        return {
            "periods": periods,
            "summary": {
                "total_periods": len(periods),
                "total_revenue_growth_pct": round(total_growth, 2),
                "compound_growth_rate_pct": round(cagr, 2),
                "latest_revenue": periods[-1]["revenue"],
                "latest_margin_pct": periods[-1]["margin_pct"],
            },
        }
