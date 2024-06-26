# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [3.1.0] - 2025-11-15

### Added
- Performance metrics module for entity benchmarking
- Training records module with certification tracking
- Accident reporting module with witness management
- Tire management module with tread depth monitoring

### Changed
- Improved error tracking with better traceback redaction
- Enhanced rate limiting with configurable windows

## [2.1.0] - 2025-07-20

### Added
- Fuel cards management with activation/deactivation
- Route optimization comparison module
- Freight billing with payment tracking
- Customs clearance tracking

### Fixed
- Pagination negative offset handling
- String length validation on all text inputs

## [2.0.0] - 2025-04-10

### Added
- Cargo management with hazardous classification
- Vehicle inspection recording
- Driver scheduling with conflict detection
- Telematics data collection

### Changed
- Migrated to BaseManager pattern for all domain modules
- Standardized audit trail format
- Updated access control to require both secret_key and api_key

### Breaking Changes
- All managers now require config dict with secret_key and api_key
- Removed direct storage access from domain methods

## [1.1.0] - 2024-09-05

### Added
- Delivery tracking with signature confirmation
- Fleet inventory with depreciation calculation
- Cost analysis with approval workflow
- Safety management with investigation tracking

### Changed
- Improved storage error handling
- Enhanced JSON formatting for logs

## [1.0.0] - 2024-05-18

### Added
- Load management module
- Warehouse operations with stock level monitoring
- Analytics dashboard with report generation
- Permit and toll management modules

### Changed
- Stabilized BaseManager API
- Added protected field enforcement in update()
- Added unknown field rejection in update()

## [0.2.0] - 2024-01-22

### Added
- GPS tracking with geofence support
- Insurance management with renewal tracking
- Dispatch operations with delivery confirmation
- Compliance monitoring with expiry alerts

### Changed
- Improved validators with coordinate checking
- Added export functionality (CSV, JSON)

## [0.1.0] - 2023-06-10

### Added
- Initial project structure
- BaseManager pattern with CRUD operations
- Vehicle tracking module
- Route planning module
- Driver management module
- Fuel management module
- Maintenance scheduling module
- JSON file-based storage backend
- CLI entry point with health checks
- Logging with JSON formatter
- Metrics collection (counters, timers, gauges)
- Error tracking with traceback redaction
- Configuration management via environment variables
- Docker support with docker-compose

