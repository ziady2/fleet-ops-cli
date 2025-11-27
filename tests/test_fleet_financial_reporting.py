"""Tests for fleet_financial_reporting."""

import pytest

from fleet_ops.exceptions import NotFoundError, ValidationError
from fleet_ops.fleet_financial_reporting import FleetFinancialReportingManager


class TestFleetFinancialReporting:
    def _make_report(self, mgr, **overrides):
        data = {
            "report_name": "Q4 2025 Report",
            "period_start": "2025-10-01",
            "period_end": "2025-12-31",
            "total_revenue": 2500000.0,
            "total_expenses": 1800000.0,
            "fuel_cost": 450000.0,
            "maintenance_cost": 180000.0,
            "insurance_cost": 120000.0,
            "depreciation_cost": 200000.0,
            "labor_cost": 550000.0,
            "toll_cost": 80000.0,
            "licensing_cost": 25000.0,
            "leasing_cost": 150000.0,
            "admin_cost": 45000.0,
            "freight_revenue": 1800000.0,
            "contract_revenue": 400000.0,
            "spot_market_revenue": 200000.0,
            "fuel_surcharge": 100000.0,
            "total_assets": 5000000.0,
            "total_liabilities": 2000000.0,
            "fleet_asset_value": 3500000.0,
            "accounts_receivable": 350000.0,
            "accounts_payable": 280000.0,
            "cash_on_hand": 500000.0,
            "total_miles": 1200000,
            "total_loads": 8500,
            "fleet_size": 50,
        }
        data.update(overrides)
        return mgr.create(data)

    def test_create(self, tmp_storage, default_config):
        mgr = FleetFinancialReportingManager(tmp_storage, default_config)
        result = self._make_report(mgr)
        assert result["report_name"] == "Q4 2025 Report"
        assert "id" in result
        assert "created_at" in result

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = FleetFinancialReportingManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"report_name": "X"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = FleetFinancialReportingManager(tmp_storage, default_config)
        item = self._make_report(mgr)
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = FleetFinancialReportingManager(tmp_storage, default_config)
        item = self._make_report(mgr)
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = FleetFinancialReportingManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(
                {
                    "report_name": "X" * 300,
                    "period_start": "2025-01-01",
                    "period_end": "2025-03-31",
                    "total_revenue": 100000,
                    "total_expenses": 80000,
                }
            )

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = FleetFinancialReportingManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = FleetFinancialReportingManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = FleetFinancialReportingManager(tmp_storage, default_config)
        self._make_report(mgr)
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_update_financials_not_found(self, tmp_storage, default_config):
        mgr = FleetFinancialReportingManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.update_financials("fake-id", 100000, 80000)

    def test_pnl_statement(self, tmp_storage, default_config):
        mgr = FleetFinancialReportingManager(tmp_storage, default_config)
        item = self._make_report(mgr)
        pnl = mgr.generate_pnl_statement(item["id"])
        assert pnl["revenue"]["total"] == 2500000.0
        assert pnl["expenses"]["total"] == 1800000.0
        assert pnl["profitability"]["gross_profit"] == 700000.0
        assert pnl["profitability"]["gross_margin_pct"] == 28.0

    def test_balance_sheet(self, tmp_storage, default_config):
        mgr = FleetFinancialReportingManager(tmp_storage, default_config)
        item = self._make_report(mgr)
        bs = mgr.generate_balance_sheet(item["id"])
        assert bs["assets"]["total_assets"] == 5000000.0
        assert bs["liabilities"]["total_liabilities"] == 2000000.0
        assert bs["equity"] == 3000000.0
        assert bs["ratios"]["current_ratio"] > 0

    def test_cash_flow(self, tmp_storage, default_config):
        mgr = FleetFinancialReportingManager(tmp_storage, default_config)
        item = self._make_report(mgr)
        cf = mgr.analyze_cash_flow(item["id"])
        assert "operating_activities" in cf
        assert "investing_activities" in cf
        assert "financing_activities" in cf
        assert cf["operating_activities"]["net_income"] == 700000.0

    def test_unit_economics(self, tmp_storage, default_config):
        mgr = FleetFinancialReportingManager(tmp_storage, default_config)
        item = self._make_report(mgr)
        ue = mgr.calculate_unit_economics(item["id"])
        assert ue["per_mile"]["revenue_per_mile"] > 0
        assert ue["per_load"]["revenue_per_load"] > 0
        assert ue["per_vehicle"]["revenue_per_vehicle"] > 0
        assert ue["totals"]["fleet_size"] == 50

    def test_financial_ratios(self, tmp_storage, default_config):
        mgr = FleetFinancialReportingManager(tmp_storage, default_config)
        item = self._make_report(mgr)
        ratios = mgr.compute_financial_ratios(item["id"])
        assert "profitability_ratios" in ratios
        assert "liquidity_ratios" in ratios
        assert "leverage_ratios" in ratios
        assert "dupont_analysis" in ratios
        assert ratios["profitability_ratios"]["net_profit_margin"] == 28.0

    def test_compare_periods(self, tmp_storage, default_config):
        mgr = FleetFinancialReportingManager(tmp_storage, default_config)
        self._make_report(
            mgr, report_name="Q3", period_start="2025-07-01", total_revenue=2000000, total_expenses=1600000
        )
        self._make_report(
            mgr, report_name="Q4", period_start="2025-10-01", total_revenue=2500000, total_expenses=1800000
        )
        result = mgr.compare_periods()
        assert len(result) == 2
        assert result[1].get("revenue_growth_pct") == 25.0
