"""Fleet Operations & Logistics Management CLI."""

from .constants import APP_NAME, APP_VERSION

__version__ = APP_VERSION
__app_name__ = APP_NAME

from .error_tracking import ErrorTracker  # noqa: F401, E402
from .health import HealthChecker  # noqa: F401, E402
from .logging_config import JsonFormatter, setup_logging  # noqa: F401, E402
from .metrics import MetricsCollector  # noqa: F401, E402

from .communication_log import CommunicationLogManager  # noqa: F401, E402
from .driver_payroll import DriverPayrollManager  # noqa: F401, E402
from .driver_wellness import DriverWellnessManager  # noqa: F401, E402
from .emissions_tracking import EmissionsTrackingManager  # noqa: F401, E402
from .fleet_auction import FleetAuctionManager  # noqa: F401, E402
from .fleet_depreciation import FleetDepreciationManager  # noqa: F401, E402
from .fuel_tax_reporting import FuelTaxReportingManager  # noqa: F401, E402
from .mileage_tracking import MileageTrackingManager  # noqa: F401, E402
from .parking_management import ParkingManagementManager  # noqa: F401, E402
from .regulatory_filings import RegulatoryFilingsManager  # noqa: F401, E402
from .roadside_assistance import RoadsideAssistanceManager  # noqa: F401, E402
from .trip_planning import TripPlanningManager  # noqa: F401, E402
from .vendor_management import VendorManagementManager  # noqa: F401, E402
from .warranty_management import WarrantyManagementManager  # noqa: F401, E402
from .weigh_station import WeighStationManager  # noqa: F401, E402

from .asset_lifecycle import AssetLifecycleManager  # noqa: F401, E402
from .driver_incentives import DriverIncentivesManager  # noqa: F401, E402
from .driver_licensing import DriverLicensingManager  # noqa: F401, E402
from .environmental_reporting import EnvironmentalReportingManager  # noqa: F401, E402
from .fleet_budgeting import FleetBudgetingManager  # noqa: F401, E402
from .fleet_compliance_audit import FleetComplianceAuditManager  # noqa: F401, E402
from .fleet_insurance_claims import FleetInsuranceClaimsManager  # noqa: F401, E402
from .fleet_reporting import FleetReportingManager  # noqa: F401, E402
from .parts_procurement import PartsProcurementManager  # noqa: F401, E402
from .service_contracts import ServiceContractsManager  # noqa: F401, E402
from .vehicle_acquisition import VehicleAcquisitionManager  # noqa: F401, E402
