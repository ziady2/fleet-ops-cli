"""Constants used throughout fleet operations."""

APP_NAME = "fleet-ops-cli"
APP_VERSION = "3.1.0"
DEFAULT_PAGE_SIZE = 50
MAX_PAGE_SIZE = 200
MAX_STRING_LENGTH = 500
MIN_OFFSET = 0
DEFAULT_RATE_LIMIT_WINDOW = 60
DEFAULT_RATE_LIMIT_MAX = 100
SUPPORTED_EXPORT_FORMATS = ("csv", "json")
SUPPORTED_FUEL_TYPES = (
    "diesel",
    "gasoline",
    "electric",
    "hybrid",
    "cng",
    "lpg",
)
VEHICLE_TYPES = (
    "truck",
    "van",
    "car",
    "bus",
    "trailer",
    "motorcycle",
    "heavy_equipment",
)
MAINTENANCE_PRIORITIES = ("low", "medium", "high", "critical")
COMPLIANCE_STATUSES = ("compliant", "non_compliant", "pending", "expired")
DRIVER_STATUSES = ("active", "inactive", "on_leave", "suspended")
DELIVERY_STATUSES = (
    "pending",
    "in_transit",
    "delivered",
    "failed",
    "returned",
)
CARGO_CLASSIFICATIONS = (
    "general",
    "hazardous",
    "perishable",
    "fragile",
    "oversized",
    "liquid",
)
INSPECTION_RESULTS = ("pass", "fail", "conditional")
PERMIT_TYPES = (
    "oversize",
    "overweight",
    "hazmat",
    "interstate",
    "international",
)
TRAINING_TYPES = (
    "safety",
    "compliance",
    "defensive_driving",
    "hazmat_handling",
    "first_aid",
    "equipment_operation",
)
LOG_LEVELS = ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL")
HEALTH_STATUS_OK = "healthy"
HEALTH_STATUS_DEGRADED = "degraded"
HEALTH_STATUS_UNHEALTHY = "unhealthy"

