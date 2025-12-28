"""Tests for domain module validation checks and query methods."""

import pytest

from fleet_ops.exceptions import ValidationError


def _mgr(cls, tmp_storage, default_config):
    return cls(tmp_storage, default_config)


VALID_DATA = {
    "accident_reporting": {
        "date": "2025-01-01",
        "location": "Hwy 1",
        "report_number": "AR-001",
        "vehicle_id": "v1",
    },
    "analytics_dashboard": {
        "period_start": "2025-01-01",
        "period_end": "2025-01-31",
        "report_name": "Monthly",
        "report_type": "summary",
    },
    "cargo_management": {
        "cargo_id_code": "CRG-001",
        "classification": "general",
        "description": "Boxes",
        "weight_kg": 500,
    },
    "compliance_monitoring": {
        "compliance_status": "compliant",
        "entity_id": "e1",
        "entity_type": "vehicle",
        "regulation": "DOT-123",
    },
    "cost_analysis": {
        "amount": 100.0,
        "category": "fuel",
        "date": "2025-01-01",
        "description": "Fuel purchase",
    },
    "customs_clearance": {
        "cargo_id": "c1",
        "declaration_number": "DCL-001",
        "destination_country": "US",
        "origin_country": "MX",
    },
    "delivery_tracking": {
        "destination": "123 Main St",
        "recipient": "Bob",
        "tracking_number": "TRK-001",
        "vehicle_id": "v1",
    },
    "dispatch_operations": {
        "destination": "Warehouse B",
        "driver_id": "d1",
        "order_number": "ORD-001",
        "vehicle_id": "v1",
    },
    "driver_management": {
        "license_number": "DL-001",
        "license_type": "CDL-A",
        "name": "Alice",
        "phone": "555-0100",
    },
    "driver_scheduling": {
        "driver_id": "d1",
        "schedule_type": "regular",
        "shift_start": "2025-01-01T08:00:00",
        "shift_end": "2025-01-01T16:00:00",
    },
    "fleet_inventory": {
        "acquisition_date": "2025-01-01",
        "asset_tag": "AST-001",
        "asset_type": "equipment",
        "description": "GPS unit",
    },
    "freight_billing": {
        "amount": 500.0,
        "billing_date": "2025-01-01",
        "customer_id": "cust1",
        "invoice_number": "INV-001",
    },
    "fuel_cards": {
        "card_number": "FC-001",
        "driver_id": "d1",
        "provider": "Shell",
        "vehicle_id": "v1",
    },
    "fuel_management": {
        "cost": 75.0,
        "fuel_type": "diesel",
        "quantity_liters": 50.0,
        "vehicle_id": "v1",
    },
    "gps_tracking": {
        "latitude": 40.7128,
        "longitude": -74.0060,
        "timestamp": "2025-01-01T12:00:00",
        "vehicle_id": "v1",
    },
    "insurance_management": {
        "coverage_type": "liability",
        "policy_number": "POL-001",
        "provider": "StateFarm",
        "vehicle_id": "v1",
    },
    "load_management": {
        "cargo_type": "pallets",
        "load_number": "LD-001",
        "vehicle_id": "v1",
        "weight_kg": 2000,
    },
    "maintenance_scheduling": {
        "maintenance_type": "oil_change",
        "priority": "medium",
        "scheduled_date": "2025-01-15",
        "vehicle_id": "v1",
    },
    "performance_metrics": {
        "entity_id": "d1",
        "entity_type": "driver",
        "metric_name": "deliveries",
        "metric_value": 95.0,
    },
    "permit_management": {
        "issue_date": "2025-01-01",
        "permit_number": "PM-001",
        "permit_type": "hazmat",
        "vehicle_id": "v1",
    },
    "route_optimization": {
        "algorithm": "dijkstra",
        "optimized_distance_km": 180.0,
        "original_distance_km": 200.0,
        "route_id": "r1",
    },
    "route_planning": {
        "destination": "Boston",
        "distance_km": 350.0,
        "name": "NYC-BOS",
        "origin": "New York",
    },
    "safety_management": {
        "date": "2025-01-01",
        "incident_type": "collision",
        "location": "I-95 Mile 50",
        "severity": "minor",
    },
    "telematics": {
        "data_type": "speed",
        "device_id": "DEV-001",
        "timestamp": "2025-01-01T12:00:00",
        "vehicle_id": "v1",
    },
    "tire_management": {
        "brand": "Michelin",
        "serial_number": "TR-001",
        "size": "295/75R22.5",
        "vehicle_id": "v1",
    },
    "toll_management": {
        "amount": 15.50,
        "date": "2025-01-01",
        "toll_plaza": "GWB",
        "vehicle_id": "v1",
    },
    "training_records": {
        "driver_id": "d1",
        "trainer": "Coach Smith",
        "training_date": "2025-01-01",
        "training_type": "safety",
    },
    "vehicle_inspection": {
        "inspection_date": "2025-01-01",
        "inspection_type": "pre-trip",
        "inspector": "John",
        "vehicle_id": "v1",
    },
    "vehicle_tracking": {
        "make": "Ford",
        "model": "F-150",
        "plate_number": "ABC-1234",
        "vehicle_type": "truck",
    },
    "warehouse_operations": {
        "item_code": "WH-001",
        "item_name": "Brake pads",
        "quantity": 100,
        "warehouse_id": "wh1",
    },
}


class TestAccidentReportingCoverage:
    def test_location_too_long(self, tmp_storage, default_config):
        from fleet_ops.accident_reporting import AccidentReportingManager

        m = _mgr(AccidentReportingManager, tmp_storage, default_config)
        d = {**VALID_DATA["accident_reporting"], "location": "X" * 250}
        with pytest.raises(ValidationError, match="too long"):
            m.create(d)

    def test_description_too_long(self, tmp_storage, default_config):
        from fleet_ops.accident_reporting import AccidentReportingManager

        m = _mgr(AccidentReportingManager, tmp_storage, default_config)
        d = {**VALID_DATA["accident_reporting"], "description": "X" * 600}
        with pytest.raises(ValidationError, match="too long"):
            m.create(d)

    def test_severity_too_long(self, tmp_storage, default_config):
        from fleet_ops.accident_reporting import AccidentReportingManager

        m = _mgr(AccidentReportingManager, tmp_storage, default_config)
        d = {**VALID_DATA["accident_reporting"], "severity": "X" * 60}
        with pytest.raises(ValidationError, match="too long"):
            m.create(d)

    def test_get_by_vehicle(self, tmp_storage, default_config):
        from fleet_ops.accident_reporting import AccidentReportingManager

        m = _mgr(AccidentReportingManager, tmp_storage, default_config)
        m.create(VALID_DATA["accident_reporting"])
        assert len(m.get_by_vehicle("v1")) == 1
        assert len(m.get_by_vehicle("none")) == 0

    def test_get_by_severity(self, tmp_storage, default_config):
        from fleet_ops.accident_reporting import AccidentReportingManager

        m = _mgr(AccidentReportingManager, tmp_storage, default_config)
        d = {**VALID_DATA["accident_reporting"], "severity": "major"}
        m.create(d)
        assert len(m.get_by_severity("major")) == 1


class TestAnalyticsDashboardCoverage:
    def test_validation_checks(self, tmp_storage, default_config):
        from fleet_ops.analytics_dashboard import AnalyticsDashboardManager

        m = _mgr(AnalyticsDashboardManager, tmp_storage, default_config)
        d = {**VALID_DATA["analytics_dashboard"], "report_name": "X" * 300}
        with pytest.raises(ValidationError, match="too long"):
            m.create(d)

    def test_summary_too_long(self, tmp_storage, default_config):
        from fleet_ops.analytics_dashboard import AnalyticsDashboardManager

        m = _mgr(AnalyticsDashboardManager, tmp_storage, default_config)
        d = {**VALID_DATA["analytics_dashboard"], "summary": "X" * 600}
        with pytest.raises(ValidationError, match="too long"):
            m.create(d)

    def test_get_by_type(self, tmp_storage, default_config):
        from fleet_ops.analytics_dashboard import AnalyticsDashboardManager

        m = _mgr(AnalyticsDashboardManager, tmp_storage, default_config)
        m.create(VALID_DATA["analytics_dashboard"])
        assert len(m.get_by_type("summary")) == 1

    def test_get_recent_reports(self, tmp_storage, default_config):
        from fleet_ops.analytics_dashboard import AnalyticsDashboardManager

        m = _mgr(AnalyticsDashboardManager, tmp_storage, default_config)
        m.create(VALID_DATA["analytics_dashboard"])
        assert len(m.get_recent_reports(limit=5)) >= 1


class TestCargoManagementCoverage:
    def test_validation(self, tmp_storage, default_config):
        from fleet_ops.cargo_management import CargoManagementManager

        m = _mgr(CargoManagementManager, tmp_storage, default_config)
        d = {**VALID_DATA["cargo_management"], "description": "X" * 600}
        with pytest.raises(ValidationError, match="too long"):
            m.create(d)

    def test_handling_too_long(self, tmp_storage, default_config):
        from fleet_ops.cargo_management import CargoManagementManager

        m = _mgr(CargoManagementManager, tmp_storage, default_config)
        d = {
            **VALID_DATA["cargo_management"],
            "handling_instructions": "X" * 600,
        }
        with pytest.raises(ValidationError, match="too long"):
            m.create(d)

    def test_get_by_classification(self, tmp_storage, default_config):
        from fleet_ops.cargo_management import CargoManagementManager

        m = _mgr(CargoManagementManager, tmp_storage, default_config)
        m.create(VALID_DATA["cargo_management"])
        assert len(m.get_by_classification("general")) == 1

    def test_get_hazardous(self, tmp_storage, default_config):
        from fleet_ops.cargo_management import CargoManagementManager

        m = _mgr(CargoManagementManager, tmp_storage, default_config)
        d = {**VALID_DATA["cargo_management"], "classification": "hazardous"}
        m.create(d)
        assert len(m.get_hazardous()) >= 1


class TestComplianceMonitoringCoverage:
    def test_validation(self, tmp_storage, default_config):
        from fleet_ops.compliance_monitoring import ComplianceMonitoringManager

        m = _mgr(ComplianceMonitoringManager, tmp_storage, default_config)
        d = {**VALID_DATA["compliance_monitoring"], "findings": "X" * 600}
        with pytest.raises(ValidationError, match="too long"):
            m.create(d)

    def test_get_by_entity(self, tmp_storage, default_config):
        from fleet_ops.compliance_monitoring import ComplianceMonitoringManager

        m = _mgr(ComplianceMonitoringManager, tmp_storage, default_config)
        m.create(VALID_DATA["compliance_monitoring"])
        assert len(m.get_by_entity("e1")) == 1

    def test_get_expiring_soon(self, tmp_storage, default_config):
        from fleet_ops.compliance_monitoring import ComplianceMonitoringManager

        m = _mgr(ComplianceMonitoringManager, tmp_storage, default_config)
        m.create(VALID_DATA["compliance_monitoring"])
        result = m.get_expiring_soon(days=30)
        assert isinstance(result, list)


class TestCostAnalysisCoverage:
    def test_validation(self, tmp_storage, default_config):
        from fleet_ops.cost_analysis import CostAnalysisManager

        m = _mgr(CostAnalysisManager, tmp_storage, default_config)
        d = {**VALID_DATA["cost_analysis"], "vendor": "X" * 300}
        with pytest.raises(ValidationError, match="too long"):
            m.create(d)

    def test_get_by_category(self, tmp_storage, default_config):
        from fleet_ops.cost_analysis import CostAnalysisManager

        m = _mgr(CostAnalysisManager, tmp_storage, default_config)
        m.create(VALID_DATA["cost_analysis"])
        assert len(m.get_by_category("fuel")) == 1

    def test_get_by_vehicle(self, tmp_storage, default_config):
        from fleet_ops.cost_analysis import CostAnalysisManager

        m = _mgr(CostAnalysisManager, tmp_storage, default_config)
        d = {**VALID_DATA["cost_analysis"], "vehicle_id": "v1"}
        m.create(d)
        assert len(m.get_by_vehicle("v1")) == 1

    def test_get_total_by_category(self, tmp_storage, default_config):
        from fleet_ops.cost_analysis import CostAnalysisManager

        m = _mgr(CostAnalysisManager, tmp_storage, default_config)
        m.create(VALID_DATA["cost_analysis"])
        totals = m.get_total_by_category()
        assert "fuel" in totals


class TestDeliveryTrackingCoverage:
    def test_validation(self, tmp_storage, default_config):
        from fleet_ops.delivery_tracking import DeliveryTrackingManager

        m = _mgr(DeliveryTrackingManager, tmp_storage, default_config)
        d = {**VALID_DATA["delivery_tracking"], "destination": "X" * 350}
        with pytest.raises(ValidationError, match="too long"):
            m.create(d)

    def test_get_by_tracking(self, tmp_storage, default_config):
        from fleet_ops.delivery_tracking import DeliveryTrackingManager

        m = _mgr(DeliveryTrackingManager, tmp_storage, default_config)
        m.create(VALID_DATA["delivery_tracking"])
        result = m.get_by_tracking("TRK-001")
        assert result is not None

    def test_get_by_driver(self, tmp_storage, default_config):
        from fleet_ops.delivery_tracking import DeliveryTrackingManager

        m = _mgr(DeliveryTrackingManager, tmp_storage, default_config)
        d = {**VALID_DATA["delivery_tracking"], "driver_id": "d1"}
        m.create(d)
        assert len(m.get_by_driver("d1")) == 1


class TestDispatchOperationsCoverage:
    def test_validation(self, tmp_storage, default_config):
        from fleet_ops.dispatch_operations import DispatchOperationsManager

        m = _mgr(DispatchOperationsManager, tmp_storage, default_config)
        d = {**VALID_DATA["dispatch_operations"], "origin": "X" * 300}
        with pytest.raises(ValidationError, match="too long"):
            m.create(d)

    def test_get_by_driver(self, tmp_storage, default_config):
        from fleet_ops.dispatch_operations import DispatchOperationsManager

        m = _mgr(DispatchOperationsManager, tmp_storage, default_config)
        m.create(VALID_DATA["dispatch_operations"])
        assert len(m.get_by_driver("d1")) == 1

    def test_get_active_dispatches(self, tmp_storage, default_config):
        from fleet_ops.dispatch_operations import DispatchOperationsManager

        m = _mgr(DispatchOperationsManager, tmp_storage, default_config)
        m.create(VALID_DATA["dispatch_operations"])
        result = m.get_active_dispatches()
        assert isinstance(result, list)


class TestDriverManagementCoverage:
    def test_validation(self, tmp_storage, default_config):
        from fleet_ops.driver_management import DriverManagementManager

        m = _mgr(DriverManagementManager, tmp_storage, default_config)
        d = {**VALID_DATA["driver_management"], "address": "X" * 600}
        with pytest.raises(ValidationError, match="too long"):
            m.create(d)

    def test_get_by_license(self, tmp_storage, default_config):
        from fleet_ops.driver_management import DriverManagementManager

        m = _mgr(DriverManagementManager, tmp_storage, default_config)
        m.create(VALID_DATA["driver_management"])
        result = m.get_by_license("DL-001")
        assert result is not None

    def test_get_active_drivers(self, tmp_storage, default_config):
        from fleet_ops.driver_management import DriverManagementManager

        m = _mgr(DriverManagementManager, tmp_storage, default_config)
        d = {**VALID_DATA["driver_management"], "driver_status": "active"}
        m.create(d)
        result = m.get_active_drivers()
        assert len(result) >= 1


class TestDriverSchedulingCoverage:
    def test_validation(self, tmp_storage, default_config):
        from fleet_ops.driver_scheduling import DriverSchedulingManager

        m = _mgr(DriverSchedulingManager, tmp_storage, default_config)
        d = {**VALID_DATA["driver_scheduling"], "notes": "X" * 600}
        with pytest.raises(ValidationError, match="too long"):
            m.create(d)

    def test_get_by_driver(self, tmp_storage, default_config):
        from fleet_ops.driver_scheduling import DriverSchedulingManager

        m = _mgr(DriverSchedulingManager, tmp_storage, default_config)
        m.create(VALID_DATA["driver_scheduling"])
        assert len(m.get_by_driver("d1")) == 1


class TestFleetInventoryCoverage:
    def test_validation(self, tmp_storage, default_config):
        from fleet_ops.fleet_inventory import FleetInventoryManager

        m = _mgr(FleetInventoryManager, tmp_storage, default_config)
        d = {**VALID_DATA["fleet_inventory"], "location": "X" * 300}
        with pytest.raises(ValidationError, match="too long"):
            m.create(d)

    def test_get_by_type(self, tmp_storage, default_config):
        from fleet_ops.fleet_inventory import FleetInventoryManager

        m = _mgr(FleetInventoryManager, tmp_storage, default_config)
        m.create(VALID_DATA["fleet_inventory"])
        assert len(m.get_by_type("equipment")) == 1


class TestFreightBillingCoverage:
    def test_validation(self, tmp_storage, default_config):
        from fleet_ops.freight_billing import FreightBillingManager

        m = _mgr(FreightBillingManager, tmp_storage, default_config)
        d = {**VALID_DATA["freight_billing"], "notes": "X" * 600}
        with pytest.raises(ValidationError, match="too long"):
            m.create(d)

    def test_get_by_customer(self, tmp_storage, default_config):
        from fleet_ops.freight_billing import FreightBillingManager

        m = _mgr(FreightBillingManager, tmp_storage, default_config)
        m.create(VALID_DATA["freight_billing"])
        assert len(m.get_by_customer("cust1")) == 1

    def test_get_overdue(self, tmp_storage, default_config):
        from fleet_ops.freight_billing import FreightBillingManager

        m = _mgr(FreightBillingManager, tmp_storage, default_config)
        m.create(VALID_DATA["freight_billing"])
        result = m.get_overdue_invoices()
        assert isinstance(result, list)


class TestFuelCardsCoverage:
    def test_validation(self, tmp_storage, default_config):
        from fleet_ops.fuel_cards import FuelCardsManager

        m = _mgr(FuelCardsManager, tmp_storage, default_config)
        d = {**VALID_DATA["fuel_cards"], "provider": "X" * 250}
        with pytest.raises(ValidationError, match="too long"):
            m.create(d)

    def test_get_by_driver(self, tmp_storage, default_config):
        from fleet_ops.fuel_cards import FuelCardsManager

        m = _mgr(FuelCardsManager, tmp_storage, default_config)
        m.create(VALID_DATA["fuel_cards"])
        assert len(m.get_by_driver("d1")) == 1


class TestFuelManagementCoverage:
    def test_validation(self, tmp_storage, default_config):
        from fleet_ops.fuel_management import FuelManagementManager

        m = _mgr(FuelManagementManager, tmp_storage, default_config)
        d = {**VALID_DATA["fuel_management"], "station": "X" * 300}
        with pytest.raises(ValidationError, match="too long"):
            m.create(d)

    def test_get_by_vehicle(self, tmp_storage, default_config):
        from fleet_ops.fuel_management import FuelManagementManager

        m = _mgr(FuelManagementManager, tmp_storage, default_config)
        m.create(VALID_DATA["fuel_management"])
        assert len(m.get_by_vehicle("v1")) == 1

    def test_get_total_cost(self, tmp_storage, default_config):
        from fleet_ops.fuel_management import FuelManagementManager

        m = _mgr(FuelManagementManager, tmp_storage, default_config)
        m.create(VALID_DATA["fuel_management"])
        total = m.get_total_cost("v1")
        assert total >= 75.0


class TestGpsTrackingCoverage:
    def test_validation(self, tmp_storage, default_config):
        from fleet_ops.gps_tracking import GpsTrackingManager

        m = _mgr(GpsTrackingManager, tmp_storage, default_config)
        d = {**VALID_DATA["gps_tracking"], "event_type": "X" * 200}
        with pytest.raises(ValidationError, match="too long"):
            m.create(d)

    def test_get_by_vehicle(self, tmp_storage, default_config):
        from fleet_ops.gps_tracking import GpsTrackingManager

        m = _mgr(GpsTrackingManager, tmp_storage, default_config)
        m.create(VALID_DATA["gps_tracking"])
        assert len(m.get_by_vehicle("v1")) == 1

    def test_get_latest_position(self, tmp_storage, default_config):
        from fleet_ops.gps_tracking import GpsTrackingManager

        m = _mgr(GpsTrackingManager, tmp_storage, default_config)
        m.create(VALID_DATA["gps_tracking"])
        pos = m.get_latest_position("v1")
        assert pos is not None

    def test_get_in_geofence(self, tmp_storage, default_config):
        from fleet_ops.gps_tracking import GpsTrackingManager

        m = _mgr(GpsTrackingManager, tmp_storage, default_config)
        d = {**VALID_DATA["gps_tracking"], "geofence_id": "gf1"}
        m.create(d)
        assert len(m.get_in_geofence("gf1")) == 1


class TestInsuranceManagementCoverage:
    def test_validation(self, tmp_storage, default_config):
        from fleet_ops.insurance_management import InsuranceManagementManager

        m = _mgr(InsuranceManagementManager, tmp_storage, default_config)
        d = {**VALID_DATA["insurance_management"], "agent_name": "X" * 300}
        with pytest.raises(ValidationError, match="too long"):
            m.create(d)

    def test_get_by_vehicle(self, tmp_storage, default_config):
        from fleet_ops.insurance_management import InsuranceManagementManager

        m = _mgr(InsuranceManagementManager, tmp_storage, default_config)
        m.create(VALID_DATA["insurance_management"])
        assert len(m.get_by_vehicle("v1")) == 1

    def test_get_expiring_soon(self, tmp_storage, default_config):
        from fleet_ops.insurance_management import InsuranceManagementManager

        m = _mgr(InsuranceManagementManager, tmp_storage, default_config)
        m.create(VALID_DATA["insurance_management"])
        result = m.get_expiring_soon(days=30)
        assert isinstance(result, list)


class TestLoadManagementCoverage:
    def test_validation(self, tmp_storage, default_config):
        from fleet_ops.load_management import LoadManagementManager

        m = _mgr(LoadManagementManager, tmp_storage, default_config)
        d = {
            **VALID_DATA["load_management"],
            "special_handling": "X" * 600,
        }
        with pytest.raises(ValidationError, match="too long"):
            m.create(d)

    def test_get_by_vehicle(self, tmp_storage, default_config):
        from fleet_ops.load_management import LoadManagementManager

        m = _mgr(LoadManagementManager, tmp_storage, default_config)
        m.create(VALID_DATA["load_management"])
        assert len(m.get_by_vehicle("v1")) == 1


class TestMaintenanceSchedulingCoverage:
    def test_validation(self, tmp_storage, default_config):
        from fleet_ops.maintenance_scheduling import (
            MaintenanceSchedulingManager,
        )

        m = _mgr(MaintenanceSchedulingManager, tmp_storage, default_config)
        d = {**VALID_DATA["maintenance_scheduling"], "facility": "X" * 300}
        with pytest.raises(ValidationError, match="too long"):
            m.create(d)

    def test_get_by_vehicle(self, tmp_storage, default_config):
        from fleet_ops.maintenance_scheduling import (
            MaintenanceSchedulingManager,
        )

        m = _mgr(MaintenanceSchedulingManager, tmp_storage, default_config)
        m.create(VALID_DATA["maintenance_scheduling"])
        assert len(m.get_by_vehicle("v1")) == 1

    def test_get_overdue(self, tmp_storage, default_config):
        from fleet_ops.maintenance_scheduling import (
            MaintenanceSchedulingManager,
        )

        m = _mgr(MaintenanceSchedulingManager, tmp_storage, default_config)
        m.create(VALID_DATA["maintenance_scheduling"])
        result = m.get_overdue()
        assert isinstance(result, list)


class TestPerformanceMetricsCoverage:
    def test_validation(self, tmp_storage, default_config):
        from fleet_ops.performance_metrics import PerformanceMetricsManager

        m = _mgr(PerformanceMetricsManager, tmp_storage, default_config)
        d = {
            **VALID_DATA["performance_metrics"],
            "methodology": "X" * 600,
        }
        with pytest.raises(ValidationError, match="too long"):
            m.create(d)

    def test_get_by_entity(self, tmp_storage, default_config):
        from fleet_ops.performance_metrics import PerformanceMetricsManager

        m = _mgr(PerformanceMetricsManager, tmp_storage, default_config)
        m.create(VALID_DATA["performance_metrics"])
        assert len(m.get_by_entity("d1")) == 1

    def test_get_by_metric(self, tmp_storage, default_config):
        from fleet_ops.performance_metrics import PerformanceMetricsManager

        m = _mgr(PerformanceMetricsManager, tmp_storage, default_config)
        m.create(VALID_DATA["performance_metrics"])
        assert len(m.get_by_metric("deliveries")) == 1

    def test_get_top_performers(self, tmp_storage, default_config):
        from fleet_ops.performance_metrics import PerformanceMetricsManager

        m = _mgr(PerformanceMetricsManager, tmp_storage, default_config)
        m.create(VALID_DATA["performance_metrics"])
        result = m.get_top_performers("deliveries")
        assert isinstance(result, list)


class TestPermitManagementCoverage:
    def test_validation(self, tmp_storage, default_config):
        from fleet_ops.permit_management import PermitManagementManager

        m = _mgr(PermitManagementManager, tmp_storage, default_config)
        d = {
            **VALID_DATA["permit_management"],
            "issuing_authority": "X" * 300,
        }
        with pytest.raises(ValidationError, match="too long"):
            m.create(d)

    def test_get_by_vehicle(self, tmp_storage, default_config):
        from fleet_ops.permit_management import PermitManagementManager

        m = _mgr(PermitManagementManager, tmp_storage, default_config)
        m.create(VALID_DATA["permit_management"])
        assert len(m.get_by_vehicle("v1")) == 1

    def test_get_expiring_soon(self, tmp_storage, default_config):
        from fleet_ops.permit_management import PermitManagementManager

        m = _mgr(PermitManagementManager, tmp_storage, default_config)
        m.create(VALID_DATA["permit_management"])
        result = m.get_expiring_soon(days=30)
        assert isinstance(result, list)


class TestRouteOptimizationCoverage:
    def test_validation(self, tmp_storage, default_config):
        from fleet_ops.route_optimization import RouteOptimizationManager

        m = _mgr(RouteOptimizationManager, tmp_storage, default_config)
        d = {**VALID_DATA["route_optimization"], "constraints": "X" * 600}
        with pytest.raises(ValidationError, match="too long"):
            m.create(d)

    def test_get_by_route(self, tmp_storage, default_config):
        from fleet_ops.route_optimization import RouteOptimizationManager

        m = _mgr(RouteOptimizationManager, tmp_storage, default_config)
        m.create(VALID_DATA["route_optimization"])
        assert len(m.get_by_route("r1")) == 1

    def test_get_best(self, tmp_storage, default_config):
        from fleet_ops.route_optimization import RouteOptimizationManager

        m = _mgr(RouteOptimizationManager, tmp_storage, default_config)
        m.create(VALID_DATA["route_optimization"])
        result = m.get_best_optimizations()
        assert isinstance(result, list)


class TestRoutePlanningCoverage:
    def test_validation(self, tmp_storage, default_config):
        from fleet_ops.route_planning import RoutePlanningManager

        m = _mgr(RoutePlanningManager, tmp_storage, default_config)
        d = {**VALID_DATA["route_planning"], "road_type": "X" * 200}
        with pytest.raises(ValidationError, match="too long"):
            m.create(d)

    def test_get_routes_by_origin(self, tmp_storage, default_config):
        from fleet_ops.route_planning import RoutePlanningManager

        m = _mgr(RoutePlanningManager, tmp_storage, default_config)
        m.create(VALID_DATA["route_planning"])
        assert len(m.get_routes_by_origin("New York")) == 1


class TestSafetyManagementCoverage:
    def test_validation(self, tmp_storage, default_config):
        from fleet_ops.safety_management import SafetyManagementManager

        m = _mgr(SafetyManagementManager, tmp_storage, default_config)
        d = {
            **VALID_DATA["safety_management"],
            "corrective_action": "X" * 600,
        }
        with pytest.raises(ValidationError, match="too long"):
            m.create(d)

    def test_get_by_severity(self, tmp_storage, default_config):
        from fleet_ops.safety_management import SafetyManagementManager

        m = _mgr(SafetyManagementManager, tmp_storage, default_config)
        m.create(VALID_DATA["safety_management"])
        assert len(m.get_by_severity("minor")) == 1

    def test_get_by_vehicle(self, tmp_storage, default_config):
        from fleet_ops.safety_management import SafetyManagementManager

        m = _mgr(SafetyManagementManager, tmp_storage, default_config)
        d = {**VALID_DATA["safety_management"], "vehicle_id": "v1"}
        m.create(d)
        assert len(m.get_by_vehicle("v1")) == 1


class TestTelematicsCoverage:
    def test_validation(self, tmp_storage, default_config):
        from fleet_ops.telematics import TelematicsManager

        m = _mgr(TelematicsManager, tmp_storage, default_config)
        d = {
            **VALID_DATA["telematics"],
            "firmware_version": "X" * 200,
        }
        with pytest.raises(ValidationError, match="too long"):
            m.create(d)

    def test_get_by_vehicle(self, tmp_storage, default_config):
        from fleet_ops.telematics import TelematicsManager

        m = _mgr(TelematicsManager, tmp_storage, default_config)
        m.create(VALID_DATA["telematics"])
        assert len(m.get_by_vehicle("v1")) == 1

    def test_get_by_device(self, tmp_storage, default_config):
        from fleet_ops.telematics import TelematicsManager

        m = _mgr(TelematicsManager, tmp_storage, default_config)
        m.create(VALID_DATA["telematics"])
        assert len(m.get_by_device("DEV-001")) == 1

    def test_get_diagnostics(self, tmp_storage, default_config):
        from fleet_ops.telematics import TelematicsManager

        m = _mgr(TelematicsManager, tmp_storage, default_config)
        d = {**VALID_DATA["telematics"], "diagnostic_codes": "P0301"}
        m.create(d)
        result = m.get_diagnostics("v1")
        assert isinstance(result, list)


class TestTireManagementCoverage:
    def test_validation(self, tmp_storage, default_config):
        from fleet_ops.tire_management import TireManagementManager

        m = _mgr(TireManagementManager, tmp_storage, default_config)
        d = {**VALID_DATA["tire_management"], "condition": "X" * 200}
        with pytest.raises(ValidationError, match="too long"):
            m.create(d)

    def test_get_by_vehicle(self, tmp_storage, default_config):
        from fleet_ops.tire_management import TireManagementManager

        m = _mgr(TireManagementManager, tmp_storage, default_config)
        m.create(VALID_DATA["tire_management"])
        assert len(m.get_by_vehicle("v1")) == 1


class TestTollManagementCoverage:
    def test_validation(self, tmp_storage, default_config):
        from fleet_ops.toll_management import TollManagementManager

        m = _mgr(TollManagementManager, tmp_storage, default_config)
        d = {
            **VALID_DATA["toll_management"],
            "receipt_number": "X" * 200,
        }
        with pytest.raises(ValidationError, match="too long"):
            m.create(d)

    def test_get_by_vehicle(self, tmp_storage, default_config):
        from fleet_ops.toll_management import TollManagementManager

        m = _mgr(TollManagementManager, tmp_storage, default_config)
        m.create(VALID_DATA["toll_management"])
        assert len(m.get_by_vehicle("v1")) == 1

    def test_get_total_tolls(self, tmp_storage, default_config):
        from fleet_ops.toll_management import TollManagementManager

        m = _mgr(TollManagementManager, tmp_storage, default_config)
        m.create(VALID_DATA["toll_management"])
        total = m.get_total_tolls("v1")
        assert total >= 15.0


class TestTrainingRecordsCoverage:
    def test_validation(self, tmp_storage, default_config):
        from fleet_ops.training_records import TrainingRecordsManager

        m = _mgr(TrainingRecordsManager, tmp_storage, default_config)
        d = {
            **VALID_DATA["training_records"],
            "training_provider": "X" * 300,
        }
        with pytest.raises(ValidationError, match="too long"):
            m.create(d)

    def test_get_by_driver(self, tmp_storage, default_config):
        from fleet_ops.training_records import TrainingRecordsManager

        m = _mgr(TrainingRecordsManager, tmp_storage, default_config)
        m.create(VALID_DATA["training_records"])
        assert len(m.get_by_driver("d1")) == 1

    def test_get_expiring_certs(self, tmp_storage, default_config):
        from fleet_ops.training_records import TrainingRecordsManager

        m = _mgr(TrainingRecordsManager, tmp_storage, default_config)
        m.create(VALID_DATA["training_records"])
        result = m.get_expiring_certifications(days=90)
        assert isinstance(result, list)


class TestVehicleInspectionCoverage:
    def test_validation(self, tmp_storage, default_config):
        from fleet_ops.vehicle_inspection import VehicleInspectionManager

        m = _mgr(VehicleInspectionManager, tmp_storage, default_config)
        d = {**VALID_DATA["vehicle_inspection"], "findings": "X" * 600}
        with pytest.raises(ValidationError, match="too long"):
            m.create(d)

    def test_get_by_vehicle(self, tmp_storage, default_config):
        from fleet_ops.vehicle_inspection import VehicleInspectionManager

        m = _mgr(VehicleInspectionManager, tmp_storage, default_config)
        m.create(VALID_DATA["vehicle_inspection"])
        assert len(m.get_by_vehicle("v1")) == 1


class TestVehicleTrackingCoverage:
    def test_validation(self, tmp_storage, default_config):
        from fleet_ops.vehicle_tracking import VehicleTrackingManager

        m = _mgr(VehicleTrackingManager, tmp_storage, default_config)
        d = {**VALID_DATA["vehicle_tracking"], "color": "X" * 200}
        with pytest.raises(ValidationError, match="too long"):
            m.create(d)

    def test_get_by_plate(self, tmp_storage, default_config):
        from fleet_ops.vehicle_tracking import VehicleTrackingManager

        m = _mgr(VehicleTrackingManager, tmp_storage, default_config)
        m.create(VALID_DATA["vehicle_tracking"])
        result = m.get_by_plate("ABC-1234")
        assert result is not None

    def test_get_vehicles_by_type(self, tmp_storage, default_config):
        from fleet_ops.vehicle_tracking import VehicleTrackingManager

        m = _mgr(VehicleTrackingManager, tmp_storage, default_config)
        m.create(VALID_DATA["vehicle_tracking"])
        assert len(m.get_vehicles_by_type("truck")) == 1


class TestWarehouseOperationsCoverage:
    def test_validation(self, tmp_storage, default_config):
        from fleet_ops.warehouse_operations import WarehouseOperationsManager

        m = _mgr(WarehouseOperationsManager, tmp_storage, default_config)
        d = {**VALID_DATA["warehouse_operations"], "supplier": "X" * 300}
        with pytest.raises(ValidationError, match="too long"):
            m.create(d)

    def test_get_by_warehouse(self, tmp_storage, default_config):
        from fleet_ops.warehouse_operations import WarehouseOperationsManager

        m = _mgr(WarehouseOperationsManager, tmp_storage, default_config)
        m.create(VALID_DATA["warehouse_operations"])
        assert len(m.get_by_warehouse("wh1")) == 1
