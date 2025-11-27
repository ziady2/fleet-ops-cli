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

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines on how to contribute to this project.

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details.

## Changelog

See [CHANGELOG.md](CHANGELOG.md) for a history of changes.
