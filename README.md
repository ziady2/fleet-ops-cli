# Fleet Operations & Logistics Management CLI

A comprehensive command-line tool for managing fleet operations, logistics, and transportation workflows. Built with Python's standard library for zero-dependency deployments.

## Table of Contents

- [Overview](#overview)
- [Features](#features)
- [Installation](#installation)
- [Quick Start](#quick-start)
- [Architecture](#architecture)
- [Configuration](#configuration)
- [Usage](#usage)
- [Domain Modules](#domain-modules)
- [API Reference](#api-reference)
- [Testing](#testing)
- [Deployment](#deployment)
- [Security](#security)
- [Contributing](#contributing)

## Overview

Fleet Operations CLI (`fleet-ops`) provides a unified platform for managing all aspects of fleet and logistics operations. From vehicle tracking and driver management to cargo handling and customs clearance, the system covers the entire lifecycle of fleet operations.

The application uses a JSON file-based storage backend, making it lightweight and easy to deploy without external database dependencies. All operations include audit trails, rate limiting, and access control.

### Key Design Principles

- **Zero external dependencies**: Uses only Python standard library modules
- **Audit everything**: Every mutation is recorded with timestamps and details
- **Access control**: All operations require valid credentials
- **Rate limiting**: Built-in protection against excessive requests
- **Pagination**: All list operations support offset-based pagination
- **Input validation**: String length limits and required field checks on all inputs

## Features

- **Vehicle Tracking**: Monitor vehicle locations, assignments, and mileage
- **Route Planning**: Create and optimize delivery routes
- **Driver Management**: Track driver information, licenses, and assignments
- **Fuel Management**: Record fuel consumption and costs per vehicle
- **Maintenance Scheduling**: Schedule and track vehicle maintenance
- **Compliance Monitoring**: Monitor regulatory compliance status
- **GPS Tracking**: Store and query GPS position data
- **Insurance Management**: Track insurance policies and renewals
- **Dispatch Operations**: Manage dispatch orders and deliveries
- **Analytics Dashboard**: Generate and view operational reports
- **Load Management**: Track cargo loads and vehicle capacity
- **Warehouse Operations**: Manage warehouse inventory and stock levels
- **Delivery Tracking**: Track deliveries from dispatch to confirmation
- **Fleet Inventory**: Asset tracking and depreciation management
- **Cost Analysis**: Track and categorize operational costs
- **Safety Management**: Record and investigate safety incidents
- **Permit Management**: Track permits and renewal dates
- **Toll Management**: Record toll charges and transponder usage
- **Telematics**: Collect and query vehicle telematics data
- **Driver Scheduling**: Manage driver shifts and detect conflicts
- **Vehicle Inspection**: Record inspection results and findings
- **Cargo Management**: Classify and track cargo items
- **Customs Clearance**: Track customs declarations and clearance status
- **Freight Billing**: Manage invoices and payment tracking
- **Route Optimization**: Store and compare route optimization results
- **Fuel Cards**: Manage fuel card assignments and limits
- **Tire Management**: Track tire condition and tread depth
- **Accident Reporting**: Record accident details and witness information
- **Training Records**: Track driver training and certifications
- **Performance Metrics**: Measure and compare operational performance

## Installation

### From Source

```bash
git clone https://github.com/ziady2/fleet-ops-cli.git
cd fleet-ops-cli
pip install -e .
```

### Development Installation

```bash
git clone https://github.com/ziady2/fleet-ops-cli.git
cd fleet-ops-cli
pip install -r requirements-lock.txt
pip install -e .
```

## Quick Start

1. **Set up environment variables**:

```bash
cp .env.example .env
# Edit .env with your SECRET_KEY and API_KEY
```

2. **Run a health check**:

```bash
fleet-ops --data-dir ./data health
```

3. **List available collections**:

```bash
fleet-ops collections
```

4. **Use the Python API**:

```python
from fleet_ops.storage import Storage
from fleet_ops.vehicle_tracking import VehicleTrackingManager

storage = Storage("./data")
config = {
    "secret_key": "your-secret-key",
    "api_key": "your-api-key",
    "rate_limit_window": 60,
    "rate_limit_max": 100,
}

vehicles = VehicleTrackingManager(storage, config)

# Create a vehicle
vehicle = vehicles.create({
    "plate_number": "ABC-1234",
    "vehicle_type": "truck",
    "make": "Ford",
    "model": "F-150",
})

# Assign a driver
vehicles.assign_driver(vehicle["id"], "driver-001")

# Query by plate
found = vehicles.get_by_plate("ABC-1234")
```

## Architecture

The application follows a layered architecture with the BaseManager pattern at its core.

### BaseManager Pattern

All 30 domain managers inherit from `BaseManager`, which provides:

- **CRUD operations**: `create()`, `get()`, `update()`, `delete()`, `list_items()`
- **Access control**: `_check_access()` validates credentials before every operation
- **Rate limiting**: `_check_rate_limit()` prevents excessive API usage
- **Guarded writes**: `_guarded_write()` context manager wraps all mutations
- **Audit trail**: `_audit()` records every write operation
- **Input validation**: `_validate_data()` hook for domain-specific checks
- **Field protection**: `update()` prevents modification of `id`, `created_at`, `status`, `role`
- **Unknown field rejection**: `update()` rejects fields not in `_allowed_fields()`
- **Pagination**: `list_items()` supports offset/limit with negative offset protection

### Storage Layer

The `Storage` class provides JSON file-based persistence:

- Each collection is stored as a separate JSON file
- Thread-safe read/write operations
- Automatic directory creation
- Collection listing and deletion support

### Infrastructure Modules

The system includes four cross-cutting infrastructure modules integrated into the BaseManager:

- **Structured Logging** (`logging_config.py`): `JsonFormatter` produces machine-parseable JSON log lines. `setup_logging()` configures handlers for console and file output. Every BaseManager instance holds a `self.logger` bound to the manager's class name, used for write operations and query tracing.
- **Error Tracking** (`error_tracking.py`): `ErrorTracker` captures exceptions with fully redacted tracebacks — `_redact_traceback()` uses `traceback.extract_tb()` and returns only `filename:lineno in funcname` strings. Only the error type name is stored; error messages and variable values are never persisted.
- **Metrics Collection** (`metrics.py`): `MetricsCollector` tracks counters, timers, and gauges. Integrated into `BaseManager._guarded_write()` to automatically count every mutation by collection and action type.
- **Health Checks** (`health.py`): `HealthChecker` performs read-only storage verification — `_check_storage()` only reads `self.storage.load("_health_check")`, never writes. Returns structured health status for monitoring endpoints.

### Security Features

- **Access control**: Every operation requires `secret_key` and `api_key`
- **Rate limiting**: Configurable window and max request count
- **Field protection**: PROTECTED_FIELDS (`id`, `created_at`, `updated_at`, `role`, `status`, `type`) cannot be modified through `update()`
- **Unknown field rejection**: `update()` rejects fields not in `_allowed_fields()`
- **Input validation**: String length limits prevent buffer-related issues
- **Traceback redaction**: Error tracking stores error type only, never `str(error)` or variable values

## Configuration

Configuration is managed through environment variables. See `.env.example` for all available options.

| Variable | Default | Description |
|----------|---------|-------------|
| `SECRET_KEY` | (required) | Secret key for access control |
| `API_KEY` | (required) | API key for access control |
| `STORAGE_PATH` | `./data` | Path to data storage directory |
| `LOG_LEVEL` | `INFO` | Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL) |
| `LOG_FILE` | `fleet_ops.log` | Log file path |
| `PAGE_SIZE` | `50` | Default pagination page size |
| `RATE_LIMIT_WINDOW` | `60` | Rate limit window in seconds |
| `RATE_LIMIT_MAX` | `100` | Maximum requests per window |
| `ENABLE_AUDIT` | `true` | Enable audit trail logging |
| `ENABLE_METRICS` | `true` | Enable metrics collection |
| `BACKUP_ENABLED` | `false` | Enable data backups |
| `BACKUP_INTERVAL` | `3600` | Backup interval in seconds |

## Usage

### CLI Commands

```bash
# Check system health
fleet-ops health

# List all collections
fleet-ops collections

# List records in a collection
fleet-ops list vehicles --offset 0 --limit 20

# Export data
fleet-ops export vehicles --format json --output vehicles.json
fleet-ops export drivers --format csv --output drivers.csv

# Set log level
fleet-ops --log-level DEBUG health
```

### Python API

Each domain manager provides standard CRUD operations plus domain-specific methods:

```python
from fleet_ops.storage import Storage
from fleet_ops.driver_management import DriverManagementManager

storage = Storage("./data")
config = {
    "secret_key": "my-secret",
    "api_key": "my-api-key",
    "rate_limit_window": 60,
    "rate_limit_max": 100,
}

drivers = DriverManagementManager(storage, config)

# Create a driver
driver = drivers.create({
    "name": "Jane Smith",
    "license_number": "CDL-98765",
    "license_type": "CDL-A",
    "phone": "555-0199",
})

# Update driver info
drivers.update(driver["id"], {"phone": "555-0200"})

# Assign a vehicle
drivers.assign_vehicle(driver["id"], "vehicle-abc")

# List with pagination
page = drivers.list_items(offset=0, limit=10)
```

## Domain Modules

| Module | Collection | Key Operations |
|--------|-----------|----------------|
| `vehicle_tracking` | `vehicles` | Assign drivers, track mileage, filter by type |
| `route_planning` | `routes` | Optimize routes, estimate fuel consumption |
| `driver_management` | `drivers` | Assign vehicles, manage contacts, track active drivers |
| `fuel_management` | `fuel_records` | Record fuel purchases, track costs per vehicle |
| `maintenance_scheduling` | `maintenance_schedules` | Schedule, complete, and reschedule maintenance |
| `compliance_monitoring` | `compliance_records` | Monitor compliance status, track expirations |
| `gps_tracking` | `gps_records` | Track positions, geofence queries |
| `insurance_management` | `insurance_policies` | Manage policies, track renewals |
| `dispatch_operations` | `dispatch_orders` | Assign drivers, track deliveries |
| `analytics_dashboard` | `analytics_reports` | Generate summaries, query reports |
| `load_management` | `loads` | Assign vehicles, check weight limits |
| `warehouse_operations` | `warehouse_items` | Adjust stock, monitor reorder levels |
| `delivery_tracking` | `deliveries` | Track status, confirm with signatures |
| `fleet_inventory` | `fleet_assets` | Assign assets, calculate depreciation |
| `cost_analysis` | `cost_records` | Categorize costs, approve expenses |
| `safety_management` | `safety_records` | Report incidents, track investigations |
| `permit_management` | `permits` | Manage permits, track renewals |
| `toll_management` | `toll_records` | Record tolls, manage transponders |
| `telematics` | `telematics_data` | Collect telemetry, query diagnostics |
| `driver_scheduling` | `driver_schedules` | Manage shifts, detect conflicts |
| `vehicle_inspection` | `inspections` | Record results, track failures |
| `cargo_management` | `cargo_items` | Classify cargo, identify hazardous items |
| `customs_clearance` | `customs_records` | Track declarations, manage clearance |
| `freight_billing` | `freight_invoices` | Bill customers, track payments |
| `route_optimization` | `optimized_routes` | Compare algorithms, score optimizations |
| `fuel_cards` | `fuel_cards` | Activate/deactivate cards, set limits |
| `tire_management` | `tires` | Track tread depth, identify worn tires |
| `accident_reporting` | `accident_reports` | Record incidents, manage witnesses |
| `training_records` | `training_records` | Track certifications, record scores |
| `performance_metrics` | `performance_records` | Measure KPIs, rank performers |

## API Reference

### BaseManager Methods

All domain managers inherit these methods:

- `create(data: dict) -> dict`: Create a new record
- `get(item_id: str) -> dict | None`: Get a record by ID
- `update(item_id: str, data: dict) -> dict`: Update a record
- `delete(item_id: str) -> bool`: Delete a record
- `list_items(offset=0, limit=50) -> list`: List records with pagination
- `list_unbound(**kwargs) -> list`: List all records (no pagination)

### Error Handling

The application defines domain-specific exceptions:

- `FleetOpsError`: Base exception
- `ValidationError`: Input validation failure
- `NotFoundError`: Resource not found
- `DuplicateError`: Duplicate resource
- `StorageError`: Storage operation failure
- `ConfigurationError`: Invalid configuration
- `AuthenticationError`: Authentication failure
- `AuthorizationError`: Insufficient permissions
- `RateLimitError`: Rate limit exceeded
- `ExportError`: Export operation failure
- `ImportError_`: Import operation failure
- `SchedulingConflictError`: Schedule conflict detected

## Testing

### Running Tests

```bash
# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ -v --cov=src --cov-fail-under=80

# Run specific test file
pytest tests/test_vehicle_tracking.py -v

# Run tests with short traceback
pytest tests/ --tb=short -q
```

### Test Structure

Each domain module has a corresponding test file covering:

- Record creation with valid data
- Missing required field validation
- Protected field update prevention
- Unknown field rejection
- String length validation
- Domain-specific mutation operations
- Not-found error handling
- Negative offset pagination
- Delete not-found handling
- Audit trail verification
- Access control verification

## Deployment

### Docker

```bash
# Build the image
docker build -t fleet-ops .

# Run with Docker Compose
docker-compose up
```

### Production Deployment

1. Set environment variables (especially `SECRET_KEY` and `API_KEY`)
2. Configure the storage path for persistent data
3. Enable audit and metrics for monitoring
4. Set appropriate rate limits for your workload

## Security

### Best Practices

- Always set strong `SECRET_KEY` and `API_KEY` values in production
- Never commit `.env` files to version control
- Use rate limiting to prevent abuse
- Review audit logs regularly
- Keep the application updated

### Traceback Redaction

The error tracking system automatically redacts variable values from tracebacks, showing only file paths and exception types. This prevents sensitive data from leaking into error logs.

## Advanced Usage Examples

### Vehicle Tracking with Driver Assignment

```python
from fleet_ops.storage import Storage
from fleet_ops.vehicle_tracking import VehicleTrackingManager

storage = Storage("/path/to/data")
config = {"secret_key": "your-secret", "api_key": "your-key"}

mgr = VehicleTrackingManager(storage, config)

# Create a vehicle
vehicle = mgr.create({
    "plate_number": "ABC-1234",
    "vehicle_type": "truck",
    "make": "Ford",
    "model": "F-150",
    "year": 2023,
    "fuel_type": "diesel",
    "mileage": 15000,
})

# Assign a driver
mgr.assign_driver(vehicle["id"], "driver-456")

# Update mileage
mgr.update_mileage(vehicle["id"], 15500.5)

# Look up by plate number
found = mgr.get_by_plate("ABC-1234")
print(f"Vehicle: {found['make']} {found['model']}")
```

### Route Planning with Waypoints

```python
from fleet_ops.route_planning import RoutePlanningManager

mgr = RoutePlanningManager(storage, config)

route = mgr.create({
    "route_name": "Cairo to Alexandria",
    "origin": "Cairo",
    "destination": "Alexandria",
    "distance_km": 220.5,
    "estimated_time_minutes": 180,
})

# Add waypoints along the route
mgr.add_waypoint(route["id"], {
    "name": "Tanta Rest Stop",
    "km_marker": 95.0,
    "stop_duration_min": 15,
})

# Get optimized route details
details = mgr.get_route_details(route["id"])
```

### Fuel Management and Cost Tracking

```python
from fleet_ops.fuel_management import FuelManagementManager

mgr = FuelManagementManager(storage, config)

# Record a fuel purchase
record = mgr.create({
    "vehicle_id": "vh-001",
    "fuel_type": "diesel",
    "liters": 85.5,
    "cost_per_liter": 1.45,
    "total_cost": 123.98,
    "station_id": "station-42",
    "odometer": 45200,
})

# Calculate fuel efficiency
efficiency = mgr.calculate_fuel_efficiency("vh-001")
print(f"Avg consumption: {efficiency['avg_liters_per_100km']} L/100km")
```

### Insurance Premium Calculation

```python
from fleet_ops.fleet_insurance_calculator import FleetInsuranceCalculatorManager

mgr = FleetInsuranceCalculatorManager(storage, config)

policy = mgr.create({
    "vehicle_id": "vh-001",
    "vehicle_type": "truck",
    "vehicle_age_years": 5,
    "coverage_type": "comprehensive",
    "driver_experience_years": 10,
    "accident_count": 1,
    "violation_count": 0,
    "annual_mileage_km": 40000,
    "deductible": 1000,
})

# Calculate premium with all risk factors
premium = mgr.calculate_premium(policy["id"])
print(f"Annual premium: ${premium['final_annual_premium']:.2f}")
print(f"Monthly: ${premium['monthly_premium']:.2f}")
print(f"Risk score: {premium['risk_score']}")

# Fleet-wide premium analysis
total = mgr.calculate_fleet_total_premium()
print(f"Fleet total: ${total['total_estimated_premium']:.2f}")
```

### Carbon Emissions and Offset Tracking

```python
from fleet_ops.fleet_carbon_offset import FleetCarbonOffsetManager

mgr = FleetCarbonOffsetManager(storage, config)

record = mgr.create({
    "vehicle_id": "vh-001",
    "fuel_type": "diesel",
    "fuel_consumed_liters": 500.0,
    "period": "2024-Q1",
    "distance_km": 3200.0,
})

# Calculate emissions from fuel consumption
emissions = mgr.calculate_emissions(record["id"])
print(f"CO2: {emissions['co2_kg']:.2f} kg ({emissions['co2_tons']:.4f} tons)")
print(f"Offset cost: ${emissions['offset_cost_usd']:.2f}")
print(f"CO2/km: {emissions['co2_per_km']:.4f} kg/km")

# Fleet-wide carbon footprint
footprint = mgr.calculate_fleet_carbon_footprint()
print(f"Fleet CO2: {footprint['total_co2_tons']:.2f} tons")
```

### Revenue Forecasting with Linear Trends

```python
from fleet_ops.fleet_revenue_forecaster import FleetRevenueForecasterManager

mgr = FleetRevenueForecasterManager(storage, config)

# Add historical revenue data
for period, rev, cost in [
    ("2023-Q1", 120000, 95000), ("2023-Q2", 135000, 100000),
    ("2023-Q3", 142000, 105000), ("2023-Q4", 155000, 110000),
    ("2024-Q1", 160000, 112000),
]:
    mgr.create({"period": period, "revenue": rev, "cost": cost, "vehicle_count": 25})

# Forecast next 4 quarters
forecasts = mgr.forecast_linear(periods_ahead=4)
for f in forecasts:
    print(f"Period +{f['period_offset']}: ${f['predicted_revenue']:.2f}")

# Growth rate analysis
growth = mgr.calculate_growth_rates()
for g in growth:
    print(f"{g['period']}: {g['growth_pct']:+.1f}%")
```

### Route Distance Matrix (Haversine)

```python
from fleet_ops.fleet_route_distance_matrix import FleetRouteDistanceMatrixManager

mgr = FleetRouteDistanceMatrixManager(storage, config)

# Add routes with GPS coordinates
mgr.create({
    "origin_name": "Cairo",
    "origin_lat": 30.0444, "origin_lng": 31.2357,
    "dest_name": "Alexandria",
    "dest_lat": 31.2001, "dest_lng": 29.9187,
})
mgr.create({
    "origin_name": "Alexandria",
    "origin_lat": 31.2001, "origin_lng": 29.9187,
    "dest_name": "Port Said",
    "dest_lat": 31.2653, "dest_lng": 32.3019,
})

# Build full NxN distance matrix
matrix = mgr.build_distance_matrix()
for city_a in matrix["locations"]:
    for city_b in matrix["locations"]:
        dist = matrix["matrix"][city_a][city_b]
        if dist > 0:
            print(f"{city_a} → {city_b}: {dist:.1f} km")
```

### Compliance Risk Scoring

```python
from fleet_ops.fleet_compliance_risk_scorer import FleetComplianceRiskScorerManager

mgr = FleetComplianceRiskScorerManager(storage, config)

# Record violations
mgr.create({
    "vehicle_id": "vh-001",
    "inspection_date": "2024-01-15",
    "violation_category": "hours_of_service",
    "severity": "major",
    "fine_amount": 500.0,
})

# Calculate risk score
score = mgr.calculate_risk_score("vh-001")
print(f"Risk: {score['risk_score']:.1f} ({score['risk_level']})")
print(f"Unresolved: {score['unresolved_count']}")

# Fleet compliance overview
summary = mgr.get_fleet_compliance_summary()
print(f"Risk distribution: {summary['risk_distribution']}")
```

### Tire Wear Prediction

```python
from fleet_ops.fleet_tire_wear_predictor import FleetTireWearPredictorManager

mgr = FleetTireWearPredictorManager(storage, config)

tire = mgr.create({
    "vehicle_id": "vh-001",
    "tire_position": "front_left",
    "tread_depth_mm": 5.5,
    "mileage_at_measurement": 45000,
    "install_mileage": 10000,
    "initial_tread_depth_mm": 8.0,
})

# Predict when replacement is needed
prediction = mgr.predict_replacement_mileage(tire["id"])
print(f"Remaining: {prediction['remaining_km']:.0f} km")
print(f"Replace at: {prediction['replacement_mileage']:.0f} km")
print(f"Wear rate: {prediction['wear_rate_mm_per_1000km']:.2f} mm/1000km")
print(f"Life left: {prediction['tread_life_remaining_pct']:.1f}%")
```

### Operating Ratio Analysis

```python
from fleet_ops.fleet_operating_ratio import FleetOperatingRatioManager

mgr = FleetOperatingRatioManager(storage, config)

period = mgr.create({
    "period": "2024-Q1",
    "revenue": 500000.0,
    "vehicle_count": 50,
    "fuel_cost": 120000.0,
    "labor_cost": 180000.0,
    "maintenance_cost": 35000.0,
    "insurance_cost": 25000.0,
    "depreciation_cost": 40000.0,
    "toll_cost": 15000.0,
    "admin_cost": 20000.0,
})

analysis = mgr.calculate_operating_ratio(period["id"])
print(f"Operating ratio: {analysis['operating_ratio_pct']:.1f}%")
print(f"Profit margin: {analysis['margin_pct']:.1f}%")
print(f"Revenue/vehicle: ${analysis['revenue_per_vehicle']:.2f}")
print(f"Largest cost: {analysis['largest_cost_category']}")
```

## Monitoring and Observability

### Health Checks

The health checker performs read-only checks on system components:

```python
from fleet_ops.health import HealthChecker

checker = HealthChecker(storage)
result = checker.check()
print(f"Status: {result['status']}")
for component in result.get("components", []):
    print(f"  {component['component']}: {component['status']}")
```

### Metrics Collection

```python
from fleet_ops.metrics import MetricsCollector

metrics = MetricsCollector()
metrics.increment("vehicles.created")
metrics.timer("route.optimization", 1.234)
metrics.gauge("active.vehicles", 42)

snapshot = metrics.get_snapshot()
print(f"Counters: {snapshot['counters']}")
```

### Error Tracking with Redaction

```python
from fleet_ops.error_tracking import ErrorTracker

tracker = ErrorTracker(storage)
try:
    raise ValueError("Something went wrong")
except Exception as exc:
    tracker.track(exc)

# Tracebacks are automatically redacted:
# Only file paths and exception types are stored
# No variable values or sensitive data in logs
```

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines on how to contribute to this project.

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details.

## Changelog

See [CHANGELOG.md](CHANGELOG.md) for a history of changes.
