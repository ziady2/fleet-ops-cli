from fleet_ops.constants import (
    APP_NAME,
    APP_VERSION,
    CARGO_CLASSIFICATIONS,
    COMPLIANCE_STATUSES,
    DEFAULT_PAGE_SIZE,
    DEFAULT_RATE_LIMIT_MAX,
    DEFAULT_RATE_LIMIT_WINDOW,
    DELIVERY_STATUSES,
    DRIVER_STATUSES,
    HEALTH_STATUS_DEGRADED,
    HEALTH_STATUS_OK,
    HEALTH_STATUS_UNHEALTHY,
    INSPECTION_RESULTS,
    LOG_LEVELS,
    MAINTENANCE_PRIORITIES,
    MAX_PAGE_SIZE,
    MAX_STRING_LENGTH,
    MIN_OFFSET,
    PERMIT_TYPES,
    SUPPORTED_EXPORT_FORMATS,
    SUPPORTED_FUEL_TYPES,
    TRAINING_TYPES,
    VEHICLE_TYPES,
)


class TestConstants:
    def test_app_info(self):
        assert APP_NAME == "fleet-ops-cli"
        assert isinstance(APP_VERSION, str)

    def test_pagination(self):
        assert DEFAULT_PAGE_SIZE == 50
        assert MAX_PAGE_SIZE == 200
        assert MIN_OFFSET == 0

    def test_string_limits(self):
        assert MAX_STRING_LENGTH == 500

    def test_rate_limiting(self):
        assert DEFAULT_RATE_LIMIT_WINDOW == 60
        assert DEFAULT_RATE_LIMIT_MAX == 100

    def test_tuples(self):
        assert "csv" in SUPPORTED_EXPORT_FORMATS
        assert "diesel" in SUPPORTED_FUEL_TYPES
        assert "truck" in VEHICLE_TYPES
        assert "critical" in MAINTENANCE_PRIORITIES
        assert "compliant" in COMPLIANCE_STATUSES
        assert "active" in DRIVER_STATUSES
        assert "delivered" in DELIVERY_STATUSES
        assert "hazardous" in CARGO_CLASSIFICATIONS
        assert "pass" in INSPECTION_RESULTS
        assert "hazmat" in PERMIT_TYPES
        assert "safety" in TRAINING_TYPES
        assert "ERROR" in LOG_LEVELS

    def test_health_statuses(self):
        assert HEALTH_STATUS_OK == "healthy"
        assert HEALTH_STATUS_DEGRADED == "degraded"
        assert HEALTH_STATUS_UNHEALTHY == "unhealthy"
