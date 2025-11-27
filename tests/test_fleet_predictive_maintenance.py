"""Tests for fleet_predictive_maintenance."""

import math

import pytest

from fleet_ops.exceptions import NotFoundError, ValidationError
from fleet_ops.fleet_predictive_maintenance import FleetPredictiveMaintenanceManager


class TestFleetPredictiveMaintenance:
    def _make_component(self, mgr, **overrides):
        data = {
            "component_id": "ENG-001",
            "component_type": "diesel_engine",
            "vehicle_id": "VH-100",
            "install_date": "2023-01-15",
            "operating_hours": 3000,
            "weibull_shape": 2.5,
            "weibull_scale": 5000.0,
            "preventive_cost": 500,
            "corrective_cost": 2500,
            "downtime_cost_per_hour": 150,
            "avg_repair_hours": 8,
        }
        data.update(overrides)
        return mgr.create(data)

    def test_create(self, tmp_storage, default_config):
        mgr = FleetPredictiveMaintenanceManager(tmp_storage, default_config)
        result = self._make_component(mgr)
        assert result["component_id"] == "ENG-001"
        assert "id" in result
        assert "created_at" in result

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = FleetPredictiveMaintenanceManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"component_id": "X"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = FleetPredictiveMaintenanceManager(tmp_storage, default_config)
        item = self._make_component(mgr)
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = FleetPredictiveMaintenanceManager(tmp_storage, default_config)
        item = self._make_component(mgr)
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = FleetPredictiveMaintenanceManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(
                {
                    "component_id": "X" * 200,
                    "component_type": "engine",
                    "vehicle_id": "V1",
                    "install_date": "2023-01-01",
                    "operating_hours": 100,
                }
            )

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = FleetPredictiveMaintenanceManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = FleetPredictiveMaintenanceManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = FleetPredictiveMaintenanceManager(tmp_storage, default_config)
        self._make_component(mgr)
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_update_operating_hours_not_found(self, tmp_storage, default_config):
        mgr = FleetPredictiveMaintenanceManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.update_operating_hours("fake-id", 5000)

    def test_failure_probability_calculation(self, tmp_storage, default_config):
        mgr = FleetPredictiveMaintenanceManager(tmp_storage, default_config)
        item = self._make_component(mgr, operating_hours=2500)
        result = mgr.calculate_failure_probability(item["id"])
        assert result["reliability"] > 0
        assert result["failure_probability"] > 0
        assert result["reliability"] + result["failure_probability"] == pytest.approx(1.0, abs=1e-6)
        assert result["mean_time_to_failure"] > 0
        assert result["risk_level"] in ("low", "medium", "high", "critical")
        assert "rul_90pct" in result

    def test_reliability_curve(self, tmp_storage, default_config):
        mgr = FleetPredictiveMaintenanceManager(tmp_storage, default_config)
        item = self._make_component(mgr)
        result = mgr.generate_reliability_curve(item["id"], num_points=10)
        assert len(result["curve_points"]) == 11
        assert result["curve_points"][0]["reliability"] == pytest.approx(1.0, abs=1e-4)
        for i in range(1, len(result["curve_points"])):
            assert result["curve_points"][i]["reliability"] <= result["curve_points"][i - 1]["reliability"]

    def test_optimize_maintenance(self, tmp_storage, default_config):
        mgr = FleetPredictiveMaintenanceManager(tmp_storage, default_config)
        item = self._make_component(mgr)
        result = mgr.optimize_maintenance_schedule(item["id"])
        assert "optimal_replacement" in result
        assert "annual_projection" in result
        assert result["annual_projection"]["annual_savings"] >= 0

    def test_fleet_reliability_summary(self, tmp_storage, default_config):
        mgr = FleetPredictiveMaintenanceManager(tmp_storage, default_config)
        self._make_component(mgr, component_id="C1", operating_hours=1000)
        self._make_component(mgr, component_id="C2", operating_hours=4500)
        result = mgr.fleet_reliability_summary()
        assert result["total_components"] == 2
        assert result["components_analyzed"] == 2
        assert result["fleet_health"] in ("excellent", "good", "fair", "degraded", "critical")

    def test_compare_strategies(self, tmp_storage, default_config):
        mgr = FleetPredictiveMaintenanceManager(tmp_storage, default_config)
        item = self._make_component(mgr)
        result = mgr.compare_maintenance_strategies(item["id"])
        assert len(result["strategies"]) == 3
        strategy_names = {s["strategy"] for s in result["strategies"]}
        assert "run_to_failure" in strategy_names
        assert "preventive_time_based" in strategy_names
        assert "condition_based" in strategy_names

    def test_record_failure(self, tmp_storage, default_config):
        mgr = FleetPredictiveMaintenanceManager(tmp_storage, default_config)
        item = self._make_component(mgr)
        result = mgr.record_failure(item["id"], "bearing_seizure", 1800.0)
        assert len(result["failure_history"]) == 1
        assert result["failure_history"][0]["failure_mode"] == "bearing_seizure"

    def test_record_failure_not_found(self, tmp_storage, default_config):
        mgr = FleetPredictiveMaintenanceManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.record_failure("fake-id", "overheat", 500)

    def test_weibull_math_correctness(self, tmp_storage, default_config):
        mgr = FleetPredictiveMaintenanceManager(tmp_storage, default_config)
        r = mgr._weibull_reliability(0, 2.0, 1000)
        assert r == pytest.approx(1.0)
        r2 = mgr._weibull_reliability(1000, 2.0, 1000)
        expected = math.exp(-1.0)
        assert r2 == pytest.approx(expected, abs=1e-6)
        mttf = mgr._weibull_mean_life(2.0, 1000)
        assert mttf == pytest.approx(1000 * math.gamma(1.5), abs=1e-2)

    def test_negative_operating_hours_rejected(self, tmp_storage, default_config):
        mgr = FleetPredictiveMaintenanceManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="negative"):
            mgr.create(
                {
                    "component_id": "X",
                    "component_type": "engine",
                    "vehicle_id": "V1",
                    "install_date": "2023-01-01",
                    "operating_hours": -100,
                }
            )
