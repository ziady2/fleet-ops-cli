"""Fleet domain module: FleetFinancialReportingManager.

Generates fleet financial reports: profit & loss statements, balance sheet
items, cash flow analysis, revenue/cost breakdown, margin analysis,
and financial ratio computation.
"""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp


class FleetFinancialReportingManager(BaseManager):
    """Manager for fleet financial reporting and analysis."""

    COLLECTION_NAME = "fleet_financial_reporting"

    EXPENSE_CATEGORIES = [
        "fuel",
        "maintenance",
        "insurance",
        "depreciation",
        "labor",
        "tolls",
        "licensing",
        "leasing",
        "admin",
        "other",
    ]

    REVENUE_CATEGORIES = [
        "freight_revenue",
        "contract_revenue",
        "spot_market_revenue",
        "accessorial_charges",
        "fuel_surcharge",
        "detention_fees",
        "other_revenue",
    ]

    def _validate_data(self, data: dict) -> None:
        required = {
            "report_name",
            "period_start",
            "period_end",
            "total_revenue",
            "total_expenses",
        }
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("report_name", "")) > 200:
            raise ValidationError("report_name too long (max 200)")
        if len(data.get("period_start", "")) > 30:
            raise ValidationError("period_start too long (max 30)")
        if len(data.get("period_end", "")) > 30:
            raise ValidationError("period_end too long (max 30)")
        rev = data.get("total_revenue", 0)
        if not isinstance(rev, (int, float)) or rev < 0:
            raise ValidationError("total_revenue cannot be negative")
        exp = data.get("total_expenses", 0)
        if not isinstance(exp, (int, float)) or exp < 0:
            raise ValidationError("total_expenses cannot be negative")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")
        if len(data.get("currency", "")) > 10:
            raise ValidationError("currency too long (max 10)")

    def _allowed_fields(self) -> set[str]:
        return {
            "report_name",
            "period_start",
            "period_end",
            "total_revenue",
            "total_expenses",
            "fuel_cost",
            "maintenance_cost",
            "insurance_cost",
            "depreciation_cost",
            "labor_cost",
            "toll_cost",
            "licensing_cost",
            "leasing_cost",
            "admin_cost",
            "other_cost",
            "freight_revenue",
            "contract_revenue",
            "spot_market_revenue",
            "accessorial_charges",
            "fuel_surcharge",
            "detention_fees",
            "other_revenue",
            "total_assets",
            "total_liabilities",
            "fleet_asset_value",
            "accounts_receivable",
            "accounts_payable",
            "cash_on_hand",
            "total_miles",
            "total_loads",
            "fleet_size",
            "currency",
            "notes",
            "tags",
        }

    def generate_pnl_statement(self, report_id: str) -> dict:
        """Generate a detailed profit & loss statement."""
        item = self.get(report_id)
        if not item:
            raise NotFoundError(f"Report {report_id} not found")
        total_revenue = item.get("total_revenue", 0)
        if not isinstance(total_revenue, (int, float)):
            total_revenue = 0
        revenue_breakdown = {}
        total_itemized_revenue = 0.0
        for cat in self.REVENUE_CATEGORIES:
            val = item.get(cat, 0)
            if not isinstance(val, (int, float)):
                val = 0
            revenue_breakdown[cat] = round(val, 2)
            total_itemized_revenue += val
        unallocated_revenue = total_revenue - total_itemized_revenue
        if abs(unallocated_revenue) > 0.01:
            revenue_breakdown["unallocated_revenue"] = round(unallocated_revenue, 2)
        expense_breakdown = {}
        total_itemized_expense = 0.0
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
        for cat, field in expense_field_map.items():
            val = item.get(field, 0)
            if not isinstance(val, (int, float)):
                val = 0
            expense_breakdown[cat] = round(val, 2)
            total_itemized_expense += val
        total_expenses = item.get("total_expenses", 0)
        if not isinstance(total_expenses, (int, float)):
            total_expenses = 0
        unallocated_expense = total_expenses - total_itemized_expense
        if abs(unallocated_expense) > 0.01:
            expense_breakdown["unallocated"] = round(unallocated_expense, 2)
        gross_profit = total_revenue - total_expenses
        gross_margin_pct = (gross_profit / total_revenue * 100) if total_revenue > 0 else 0
        operating_expenses = sum(expense_breakdown.get(c, 0) for c in ["admin", "licensing", "insurance"])
        direct_costs = total_expenses - operating_expenses
        operating_income = total_revenue - direct_costs
        operating_margin_pct = (operating_income / total_revenue * 100) if total_revenue > 0 else 0
        depreciation = expense_breakdown.get("depreciation", 0)
        ebitda = gross_profit + depreciation
        ebitda_margin_pct = (ebitda / total_revenue * 100) if total_revenue > 0 else 0
        return {
            "report_id": report_id,
            "report_name": item.get("report_name", ""),
            "period": {
                "start": item.get("period_start", ""),
                "end": item.get("period_end", ""),
            },
            "revenue": {
                "total": round(total_revenue, 2),
                "breakdown": revenue_breakdown,
            },
            "expenses": {
                "total": round(total_expenses, 2),
                "breakdown": expense_breakdown,
            },
            "profitability": {
                "gross_profit": round(gross_profit, 2),
                "gross_margin_pct": round(gross_margin_pct, 2),
                "operating_income": round(operating_income, 2),
                "operating_margin_pct": round(operating_margin_pct, 2),
                "ebitda": round(ebitda, 2),
                "ebitda_margin_pct": round(ebitda_margin_pct, 2),
                "net_income": round(gross_profit, 2),
            },
            "currency": item.get("currency", "USD"),
        }

    def generate_balance_sheet(self, report_id: str) -> dict:
        """Generate balance sheet summary from fleet financial data."""
        item = self.get(report_id)
        if not item:
            raise NotFoundError(f"Report {report_id} not found")
        fleet_assets = item.get("fleet_asset_value", 0)
        accounts_recv = item.get("accounts_receivable", 0)
        cash = item.get("cash_on_hand", 0)
        total_assets = item.get("total_assets", 0)
        accounts_pay = item.get("accounts_payable", 0)
        total_liabilities = item.get("total_liabilities", 0)
        for name in ["fleet_assets", "accounts_recv", "cash", "total_assets", "accounts_pay", "total_liabilities"]:
            val = locals()[name]
            if not isinstance(val, (int, float)):
                locals()[name] = 0
        if not isinstance(fleet_assets, (int, float)):
            fleet_assets = 0
        if not isinstance(accounts_recv, (int, float)):
            accounts_recv = 0
        if not isinstance(cash, (int, float)):
            cash = 0
        if not isinstance(total_assets, (int, float)):
            total_assets = 0
        if not isinstance(accounts_pay, (int, float)):
            accounts_pay = 0
        if not isinstance(total_liabilities, (int, float)):
            total_liabilities = 0
        if total_assets == 0:
            total_assets = fleet_assets + accounts_recv + cash
        equity = total_assets - total_liabilities
        current_assets = cash + accounts_recv
        current_liabilities = accounts_pay
        current_ratio = current_assets / current_liabilities if current_liabilities > 0 else 0
        quick_ratio = cash / current_liabilities if current_liabilities > 0 else 0
        debt_to_equity = total_liabilities / equity if equity > 0 else 0
        debt_to_assets = total_liabilities / total_assets if total_assets > 0 else 0
        working_capital = current_assets - current_liabilities
        return {
            "report_id": report_id,
            "assets": {
                "current_assets": {
                    "cash": round(cash, 2),
                    "accounts_receivable": round(accounts_recv, 2),
                    "total_current": round(current_assets, 2),
                },
                "fixed_assets": {
                    "fleet_vehicles": round(fleet_assets, 2),
                },
                "total_assets": round(total_assets, 2),
            },
            "liabilities": {
                "current_liabilities": {
                    "accounts_payable": round(accounts_pay, 2),
                    "total_current": round(current_liabilities, 2),
                },
                "total_liabilities": round(total_liabilities, 2),
            },
            "equity": round(equity, 2),
            "ratios": {
                "current_ratio": round(current_ratio, 4),
                "quick_ratio": round(quick_ratio, 4),
                "debt_to_equity": round(debt_to_equity, 4),
                "debt_to_assets": round(debt_to_assets, 4),
                "working_capital": round(working_capital, 2),
            },
            "currency": item.get("currency", "USD"),
        }

    def analyze_cash_flow(self, report_id: str) -> dict:
        """Analyze cash flow from operations, investing, and financing."""
        item = self.get(report_id)
        if not item:
            raise NotFoundError(f"Report {report_id} not found")
        total_revenue = item.get("total_revenue", 0)
        total_expenses = item.get("total_expenses", 0)
        depreciation = item.get("depreciation_cost", 0)
        accounts_recv = item.get("accounts_receivable", 0)
        accounts_pay = item.get("accounts_payable", 0)
        fleet_assets = item.get("fleet_asset_value", 0)
        leasing = item.get("leasing_cost", 0)
        if not isinstance(total_revenue, (int, float)):
            total_revenue = 0
        if not isinstance(total_expenses, (int, float)):
            total_expenses = 0
        if not isinstance(depreciation, (int, float)):
            depreciation = 0
        if not isinstance(accounts_recv, (int, float)):
            accounts_recv = 0
        if not isinstance(accounts_pay, (int, float)):
            accounts_pay = 0
        if not isinstance(fleet_assets, (int, float)):
            fleet_assets = 0
        if not isinstance(leasing, (int, float)):
            leasing = 0
        net_income = total_revenue - total_expenses
        operating_cash = net_income + depreciation
        ar_impact = -accounts_recv * 0.1
        ap_impact = accounts_pay * 0.05
        operating_cash_adjusted = operating_cash + ar_impact + ap_impact
        capex = -fleet_assets * 0.05
        investing_cash = capex
        financing_cash = -leasing
        total_cash_flow = operating_cash_adjusted + investing_cash + financing_cash
        cash_burn_rate = -total_cash_flow if total_cash_flow < 0 else 0
        cash_on_hand = item.get("cash_on_hand", 0)
        if not isinstance(cash_on_hand, (int, float)):
            cash_on_hand = 0
        months_runway = cash_on_hand / cash_burn_rate if cash_burn_rate > 0 else float("inf")
        free_cash_flow = operating_cash_adjusted + capex
        fcf_margin = (free_cash_flow / total_revenue * 100) if total_revenue > 0 else 0
        return {
            "report_id": report_id,
            "operating_activities": {
                "net_income": round(net_income, 2),
                "depreciation_add_back": round(depreciation, 2),
                "ar_change": round(ar_impact, 2),
                "ap_change": round(ap_impact, 2),
                "net_operating_cash_flow": round(operating_cash_adjusted, 2),
            },
            "investing_activities": {
                "capital_expenditure": round(capex, 2),
                "net_investing_cash_flow": round(investing_cash, 2),
            },
            "financing_activities": {
                "lease_payments": round(-leasing, 2),
                "net_financing_cash_flow": round(financing_cash, 2),
            },
            "summary": {
                "total_cash_flow": round(total_cash_flow, 2),
                "free_cash_flow": round(free_cash_flow, 2),
                "fcf_margin_pct": round(fcf_margin, 2),
                "cash_burn_rate": round(cash_burn_rate, 2),
                "months_runway": round(months_runway, 1) if months_runway != float("inf") else "unlimited",
            },
            "currency": item.get("currency", "USD"),
        }

    def calculate_unit_economics(self, report_id: str) -> dict:
        """Calculate per-mile, per-load, and per-vehicle unit economics."""
        item = self.get(report_id)
        if not item:
            raise NotFoundError(f"Report {report_id} not found")
        total_revenue = item.get("total_revenue", 0)
        total_expenses = item.get("total_expenses", 0)
        total_miles = item.get("total_miles", 0)
        total_loads = item.get("total_loads", 0)
        fleet_size = item.get("fleet_size", 0)
        if not isinstance(total_revenue, (int, float)):
            total_revenue = 0
        if not isinstance(total_expenses, (int, float)):
            total_expenses = 0
        if not isinstance(total_miles, (int, float)):
            total_miles = 0
        if not isinstance(total_loads, (int, float)):
            total_loads = 0
        if not isinstance(fleet_size, (int, float)):
            fleet_size = 0
        net_income = total_revenue - total_expenses
        per_mile = {}
        if total_miles > 0:
            per_mile = {
                "revenue_per_mile": round(total_revenue / total_miles, 4),
                "cost_per_mile": round(total_expenses / total_miles, 4),
                "profit_per_mile": round(net_income / total_miles, 4),
            }
            fuel = item.get("fuel_cost", 0)
            maint = item.get("maintenance_cost", 0)
            if isinstance(fuel, (int, float)):
                per_mile["fuel_cost_per_mile"] = round(fuel / total_miles, 4)
            if isinstance(maint, (int, float)):
                per_mile["maintenance_cost_per_mile"] = round(maint / total_miles, 4)
        per_load = {}
        if total_loads > 0:
            per_load = {
                "revenue_per_load": round(total_revenue / total_loads, 2),
                "cost_per_load": round(total_expenses / total_loads, 2),
                "profit_per_load": round(net_income / total_loads, 2),
                "miles_per_load": round(total_miles / total_loads, 1) if total_miles > 0 else 0,
            }
        per_vehicle = {}
        if fleet_size > 0:
            per_vehicle = {
                "revenue_per_vehicle": round(total_revenue / fleet_size, 2),
                "cost_per_vehicle": round(total_expenses / fleet_size, 2),
                "profit_per_vehicle": round(net_income / fleet_size, 2),
                "miles_per_vehicle": round(total_miles / fleet_size, 0) if total_miles > 0 else 0,
                "loads_per_vehicle": round(total_loads / fleet_size, 1) if total_loads > 0 else 0,
            }
        return {
            "report_id": report_id,
            "per_mile": per_mile,
            "per_load": per_load,
            "per_vehicle": per_vehicle,
            "totals": {
                "total_revenue": round(total_revenue, 2),
                "total_expenses": round(total_expenses, 2),
                "net_income": round(net_income, 2),
                "total_miles": total_miles,
                "total_loads": total_loads,
                "fleet_size": fleet_size,
            },
        }

    def compute_financial_ratios(self, report_id: str) -> dict:
        """Compute comprehensive financial ratios for the fleet."""
        item = self.get(report_id)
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
        for name in ["revenue", "expenses", "assets", "liabilities", "fleet_value", "cash", "ar", "ap"]:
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
        efficiency = {}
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
        items = self.list_unbound()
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
        item = self.get(report_id)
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
        items = self.list_unbound()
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

    def update_financials(self, report_id: str, revenue: float, expenses: float) -> dict:
        """Update revenue and expense totals for a report."""
        if revenue < 0:
            raise ValidationError("Revenue cannot be negative")
        if expenses < 0:
            raise ValidationError("Expenses cannot be negative")
        with self._guarded_write("update_financials", report_id) as items:
            item = next((i for i in items if i["id"] == report_id), None)
            if not item:
                raise NotFoundError(f"Report {report_id} not found")
            item["total_revenue"] = revenue
            item["total_expenses"] = expenses
            item["updated_at"] = current_timestamp()
        self._audit(
            "update_financials",
            report_id,
            {
                "total_revenue": revenue,
                "total_expenses": expenses,
            },
        )
        return item
