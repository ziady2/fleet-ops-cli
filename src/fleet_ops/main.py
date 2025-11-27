"""Main module for fleet operations application."""

from .cli import main
from .config import Config
from .error_tracking import ErrorTracker
from .exceptions import ConfigurationError
from .health import HealthChecker
from .logging_config import setup_logging
from .metrics import MetricsCollector
from .storage import Storage


class FleetOpsApp:
    """Main application class orchestrating fleet operations."""

    def __init__(self, config: Config | None = None) -> None:
        self.config = config or Config()
        self.logger = setup_logging(
            level=self.config.log_level,
            log_file=self.config.log_file,
        )
        self.storage = Storage(self.config.storage_path)
        self.metrics = MetricsCollector()
        self.error_tracker = ErrorTracker(self.storage)
        self.health_checker = HealthChecker(self.storage)

    def initialize(self) -> None:
        """Validate config and prepare the application."""
        try:
            self.config.validate()
        except ConfigurationError:
            self.logger.warning("Running with incomplete configuration")
        if not self.config.enable_metrics:
            self.logger.info("Metrics collection disabled")
        if self.config.backup_enabled:
            self.logger.info(
                "Backups enabled (interval: %ds)",
                self.config.backup_interval,
            )

    def check_health(self) -> dict:
        """Run health checks and record metrics."""
        start = self.metrics.start_timer()
        result = self.health_checker.check()
        self.metrics.stop_timer("health_check", start)
        self.metrics.increment("health_checks")
        return result

    def get_metrics(self) -> dict:
        """Return current metrics snapshot."""
        return self.metrics.snapshot()

    def handle_error(self, error: Exception, context: str = "") -> dict:
        """Track an error and log it. Never logs str(error) to avoid leaking PII."""
        self.logger.error("Error in %s: %s", context, type(error).__name__)
        self.metrics.increment("errors")
        return self.error_tracker.track(error, context)

    def run(self) -> int:
        """Run the CLI application."""
        return main()


def run() -> int:
    """Module-level entry point."""
    return main()
