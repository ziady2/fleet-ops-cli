"""Fleet Operations & Logistics Management CLI."""

from .constants import APP_NAME, APP_VERSION

__version__ = APP_VERSION
__app_name__ = APP_NAME

from .asset_lifecycle import AssetLifecycleManager  # noqa: F401, E402
from .cargo_temperature import CargoTemperatureManager  # noqa: F401, E402
from .cargo_tracking import CargoTrackingManager  # noqa: F401, E402
from .communication_log import CommunicationLogManager  # noqa: F401, E402
from .dispatch_management import DispatchManagementManager  # noqa: F401, E402
from .driver_behavior import DriverBehaviorManager  # noqa: F401, E402
from .driver_compliance import DriverComplianceManager  # noqa: F401, E402
from .driver_fatigue import DriverFatigueManager  # noqa: F401, E402
from .driver_incentives import DriverIncentivesManager  # noqa: F401, E402
from .driver_licensing import DriverLicensingManager  # noqa: F401, E402
from .driver_onboarding import DriverOnboardingManager  # noqa: F401, E402
from .driver_payroll import DriverPayrollManager  # noqa: F401, E402
from .driver_performance import DriverPerformanceManager  # noqa: F401, E402
from .driver_wellness import DriverWellnessManager  # noqa: F401, E402
from .emissions_tracking import EmissionsTrackingManager  # noqa: F401, E402
from .environmental_reporting import EnvironmentalReportingManager  # noqa: F401, E402
from .equipment_calibration import EquipmentCalibrationManager  # noqa: F401, E402
from .error_tracking import ErrorTracker  # noqa: F401, E402

# Batch 10
from .fleet_accessory_tracking import FleetAccessoryTrackingManager  # noqa: F401, E402
from .fleet_accident_cost_analyzer import FleetAccidentCostAnalyzerManager  # noqa: F401, E402
from .fleet_analytics import FleetAnalyticsManager  # noqa: F401, E402
from .fleet_asset_tracking import FleetAssetTrackingManager  # noqa: F401, E402
from .fleet_auction import FleetAuctionManager  # noqa: F401, E402

# Batch 7
from .fleet_auction_management import FleetAuctionManagementManager  # noqa: F401, E402
from .fleet_audit_trail import FleetAuditTrailManager  # noqa: F401, E402

# Batch 12
from .fleet_axle_monitoring import FleetAxleMonitoringManager  # noqa: F401, E402
from .fleet_battery_management import FleetBatteryManagementManager  # noqa: F401, E402

# Batch 8
from .fleet_benchmarking import FleetBenchmarkingManager  # noqa: F401, E402
from .fleet_border_crossing import FleetBorderCrossingManager  # noqa: F401, E402
from .fleet_brake_monitoring import FleetBrakeMonitoringManager  # noqa: F401, E402

# Batch 11
from .fleet_branding_management import FleetBrandingManagementManager  # noqa: F401, E402

# Batch 17: Final modules
from .fleet_break_even_analysis import FleetBreakEvenAnalysisManager  # noqa: F401, E402
from .fleet_budgeting import FleetBudgetingManager  # noqa: F401, E402
from .fleet_capacity_planning import FleetCapacityPlanningManager  # noqa: F401, E402
from .fleet_carbon_offset import FleetCarbonOffsetManager  # noqa: F401, E402
from .fleet_carbon_tracking import FleetCarbonTrackingManager  # noqa: F401, E402
from .fleet_cleaning_schedule import FleetCleaningScheduleManager  # noqa: F401, E402
from .fleet_client_portal import FleetClientPortalManager  # noqa: F401, E402
from .fleet_communication_log import FleetCommunicationLogManager  # noqa: F401, E402
from .fleet_communications import FleetCommunicationsManager  # noqa: F401, E402
from .fleet_compliance_audit import FleetComplianceAuditManager  # noqa: F401, E402
from .fleet_compliance_risk_scorer import FleetComplianceRiskScorerManager  # noqa: F401, E402
from .fleet_compliance_scoring import FleetComplianceScoringManager  # noqa: F401, E402

# Batch 9
from .fleet_contract_billing import FleetContractBillingManager  # noqa: F401, E402
from .fleet_contract_negotiation import FleetContractNegotiationManager  # noqa: F401, E402
from .fleet_cost_center import FleetCostCenterManager  # noqa: F401, E402
from .fleet_cross_dock import FleetCrossDockManager  # noqa: F401, E402
from .fleet_customer_satisfaction import FleetCustomerSatisfactionManager  # noqa: F401, E402
from .fleet_customs_documentation import FleetCustomsDocumentationManager  # noqa: F401, E402
from .fleet_cybersecurity import FleetCybersecurityManager  # noqa: F401, E402
from .fleet_data_governance import FleetDataGovernanceManager  # noqa: F401, E402
from .fleet_demand_forecasting import FleetDemandForecastingManager  # noqa: F401, E402
from .fleet_depot_operations import FleetDepotOperationsManager  # noqa: F401, E402
from .fleet_depreciation import FleetDepreciationManager  # noqa: F401, E402

# Batch 13
from .fleet_depreciation_calculator import FleetDepreciationCalculatorManager  # noqa: F401, E402
from .fleet_document_management import FleetDocumentManagementManager  # noqa: F401, E402
from .fleet_documentation import FleetDocumentationManager  # noqa: F401, E402
from .fleet_downtime_tracker import FleetDowntimeTrackerManager  # noqa: F401, E402
from .fleet_driver_compensation import FleetDriverCompensationManager  # noqa: F401, E402
from .fleet_driver_fatigue_monitoring import FleetDriverFatigueMonitoringManager  # noqa: F401, E402
from .fleet_driver_medical import FleetDriverMedicalManager  # noqa: F401, E402
from .fleet_driver_payroll import FleetDriverPayrollManager  # noqa: F401, E402
from .fleet_driver_scoring import FleetDriverScoringManager  # noqa: F401, E402
from .fleet_electrification import FleetElectrificationManager  # noqa: F401, E402
from .fleet_emergency_response import FleetEmergencyResponseManager  # noqa: F401, E402
from .fleet_emissions_tracking import FleetEmissionsTrackingManager  # noqa: F401, E402
from .fleet_ev_charging import FleetEvChargingManager  # noqa: F401, E402
from .fleet_exhaust_monitoring import FleetExhaustMonitoringManager  # noqa: F401, E402

# Batch 19: Final module
from .fleet_financial_analysis import FinancialAnalysisMixin  # noqa: F401, E402
from .fleet_financial_reporting import FleetFinancialReportingManager  # noqa: F401, E402
from .fleet_fleet_sharing import FleetFleetSharingManager  # noqa: F401, E402
from .fleet_fleet_valuation import FleetFleetValuationManager  # noqa: F401, E402
from .fleet_fuel_efficiency import FleetFuelEfficiencyManager  # noqa: F401, E402
from .fleet_fuel_price_tracker import FleetFuelPriceTrackerManager  # noqa: F401, E402
from .fleet_fuel_theft_detection import FleetFuelTheftDetectionManager  # noqa: F401, E402
from .fleet_geofencing import FleetGeofencingManager  # noqa: F401, E402
from .fleet_hazmat_compliance import FleetHazmatComplianceManager  # noqa: F401, E402
from .fleet_horn_testing import FleetHornTestingManager  # noqa: F401, E402
from .fleet_hvac_monitoring import FleetHvacMonitoringManager  # noqa: F401, E402
from .fleet_incident_analysis import FleetIncidentAnalysisManager  # noqa: F401, E402
from .fleet_incident_response import FleetIncidentResponseManager  # noqa: F401, E402

# Batch 14: Heavy-computation domain modules
from .fleet_insurance_calculator import FleetInsuranceCalculatorManager  # noqa: F401, E402
from .fleet_insurance_claims import FleetInsuranceClaimsManager  # noqa: F401, E402
from .fleet_integration import FleetIntegrationManager  # noqa: F401, E402
from .fleet_key_management import FleetKeyManagementManager  # noqa: F401, E402
from .fleet_kpi_dashboard import FleetKpiDashboardManager  # noqa: F401, E402
from .fleet_last_mile import FleetLastMileManager  # noqa: F401, E402
from .fleet_lease_accounting import FleetLeaseAccountingManager  # noqa: F401, E402
from .fleet_lease_tracker import FleetLeaseTrackerManager  # noqa: F401, E402
from .fleet_lifecycle_costing import FleetLifecycleCostingManager  # noqa: F401, E402
from .fleet_lighting_inspection import FleetLightingInspectionManager  # noqa: F401, E402
from .fleet_load_optimization import FleetLoadOptimizationManager  # noqa: F401, E402
from .fleet_mirror_inspection import FleetMirrorInspectionManager  # noqa: F401, E402
from .fleet_mobile_workshop import FleetMobileWorkshopManager  # noqa: F401, E402
from .fleet_multi_modal_transport import FleetMultiModalTransportManager  # noqa: F401, E402
from .fleet_notifications import FleetNotificationsManager  # noqa: F401, E402
from .fleet_odometer_verification import FleetOdometerVerificationManager  # noqa: F401, E402

# Batch 15: Heavy-computation domain modules
from .fleet_operating_ratio import FleetOperatingRatioManager  # noqa: F401, E402
from .fleet_operations_center import FleetOperationsCenterManager  # noqa: F401, E402
from .fleet_overnight_parking import FleetOvernightParkingManager  # noqa: F401, E402
from .fleet_parking_management import FleetParkingManagementManager  # noqa: F401, E402
from .fleet_parts_inventory import FleetPartsInventoryManager  # noqa: F401, E402
from .fleet_payload_optimization import FleetPayloadOptimizationManager  # noqa: F401, E402
from .fleet_penalty_tracker import FleetPenaltyTrackerManager  # noqa: F401, E402

# Batch 18: Final module
from .fleet_predictive_maintenance import FleetPredictiveMaintenanceManager  # noqa: F401, E402
from .fleet_quality_assurance import FleetQualityAssuranceManager  # noqa: F401, E402
from .fleet_refrigeration_monitoring import FleetRefrigerationMonitoringManager  # noqa: F401, E402
from .fleet_registration_renewal import FleetRegistrationRenewalManager  # noqa: F401, E402
from .fleet_regulatory_filings import FleetRegulatoryFilingsManager  # noqa: F401, E402
from .fleet_relay_planning import FleetRelayPlanningManager  # noqa: F401, E402
from .fleet_remarketing import FleetRemarketingManager  # noqa: F401, E402
from .fleet_reporting import FleetReportingManager  # noqa: F401, E402
from .fleet_revenue_forecaster import FleetRevenueForecasterManager  # noqa: F401, E402
from .fleet_risk_management import FleetRiskManagementManager  # noqa: F401, E402
from .fleet_roadside_assistance import FleetRoadsideAssistanceManager  # noqa: F401, E402

# Batch 16: Final heavy-computation domain modules
from .fleet_roi_calculator import FleetRoiCalculatorManager  # noqa: F401, E402
from .fleet_route_analytics import FleetRouteAnalyticsManager  # noqa: F401, E402
from .fleet_route_distance_matrix import FleetRouteDistanceMatrixManager  # noqa: F401, E402
from .fleet_route_profitability import FleetRouteProfitabilityManager  # noqa: F401, E402
from .fleet_route_scheduling import FleetRouteSchedulingManager  # noqa: F401, E402
from .fleet_scheduling import FleetSchedulingManager  # noqa: F401, E402
from .fleet_seasonal_planning import FleetSeasonalPlanningManager  # noqa: F401, E402
from .fleet_seat_inspection import FleetSeatInspectionManager  # noqa: F401, E402
from .fleet_service_interval import FleetServiceIntervalManager  # noqa: F401, E402
from .fleet_sla_management import FleetSlaManagementManager  # noqa: F401, E402
from .fleet_speed_monitoring import FleetSpeedMonitoringManager  # noqa: F401, E402
from .fleet_steering_inspection import FleetSteeringInspectionManager  # noqa: F401, E402
from .fleet_subcontractor_management import FleetSubcontractorManagementManager  # noqa: F401, E402
from .fleet_suspension_monitoring import FleetSuspensionMonitoringManager  # noqa: F401, E402
from .fleet_sustainability import FleetSustainabilityManager  # noqa: F401, E402
from .fleet_tax_reporting import FleetTaxReportingManager  # noqa: F401, E402
from .fleet_tco_analysis import FleetTcoAnalysisManager  # noqa: F401, E402
from .fleet_telematics_analysis import FleetTelematicsAnalysisManager  # noqa: F401, E402
from .fleet_tire_wear_predictor import FleetTireWearPredictorManager  # noqa: F401, E402
from .fleet_trip_logging import FleetTripLoggingManager  # noqa: F401, E402
from .fleet_utilization import FleetUtilizationManager  # noqa: F401, E402
from .fleet_utilization_rate import FleetUtilizationRateManager  # noqa: F401, E402
from .fleet_vendor_audit import FleetVendorAuditManager  # noqa: F401, E402
from .fleet_vendor_negotiation import FleetVendorNegotiationManager  # noqa: F401, E402
from .fleet_vendor_scoring import FleetVendorScoringManager  # noqa: F401, E402
from .fleet_warranty_management import FleetWarrantyManagementManager  # noqa: F401, E402
from .fleet_wash_service import FleetWashServiceManager  # noqa: F401, E402
from .fleet_weather_routing import FleetWeatherRoutingManager  # noqa: F401, E402
from .fleet_weight_compliance import FleetWeightComplianceManager  # noqa: F401, E402
from .fleet_weight_distribution import FleetWeightDistributionManager  # noqa: F401, E402
from .fleet_windshield_repair import FleetWindshieldRepairManager  # noqa: F401, E402
from .fleet_wiper_inspection import FleetWiperInspectionManager  # noqa: F401, E402
from .fleet_workforce_planning import FleetWorkforcePlanningManager  # noqa: F401, E402
from .fleet_yard_management import FleetYardManagementManager  # noqa: F401, E402
from .fuel_optimization import FuelOptimizationManager  # noqa: F401, E402
from .fuel_tax_reporting import FuelTaxReportingManager  # noqa: F401, E402
from .health import HealthChecker  # noqa: F401, E402
from .incident_management import IncidentManagementManager  # noqa: F401, E402
from .logging_config import JsonFormatter, setup_logging  # noqa: F401, E402
from .metrics import MetricsCollector, MetricsRegistry  # noqa: F401, E402
from .mileage_tracking import MileageTrackingManager  # noqa: F401, E402
from .parking_management import ParkingManagementManager  # noqa: F401, E402
from .parts_procurement import PartsProcurementManager  # noqa: F401, E402
from .predictive_maintenance import PredictiveMaintenanceManager  # noqa: F401, E402
from .regulatory_filings import RegulatoryFilingsManager  # noqa: F401, E402
from .reliability_math import (  # noqa: F401, E402
    optimal_replacement_interval,
    remaining_useful_life,
    weibull_failure_probability,
    weibull_mean_life,
    weibull_reliability,
)
from .roadside_assistance import RoadsideAssistanceManager  # noqa: F401, E402
from .route_compliance import RouteComplianceManager  # noqa: F401, E402
from .service_contracts import ServiceContractsManager  # noqa: F401, E402
from .supply_chain_visibility import SupplyChainVisibilityManager  # noqa: F401, E402
from .telematics_analytics import TelematicsAnalyticsManager  # noqa: F401, E402
from .trip_planning import TripPlanningManager  # noqa: F401, E402
from .vehicle_acquisition import VehicleAcquisitionManager  # noqa: F401, E402
from .vendor_management import VendorManagementManager  # noqa: F401, E402
from .warranty_management import WarrantyManagementManager  # noqa: F401, E402
from .weigh_station import WeighStationManager  # noqa: F401, E402
