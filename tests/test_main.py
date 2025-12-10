"""Tests for FleetOpsApp."""

import os

from fleet_ops.config import Config
from fleet_ops.main import FleetOpsApp


class TestFleetOpsApp:
    def test_init(self, tmp_path):
        os.environ["SECRET_KEY"] = "test"
        os.environ["API_KEY"] = "test"
        os.environ["STORAGE_PATH"] = str(tmp_path / "data")
        config = Config()
        app = FleetOpsApp(config)
        assert app.config is config
        assert app.storage is not None
        assert app.metrics is not None
        assert app.error_tracker is not None
        assert app.health_checker is not None
        os.environ.pop("SECRET_KEY", None)
        os.environ.pop("API_KEY", None)
        os.environ.pop("STORAGE_PATH", None)

    def test_check_health(self, tmp_path):
        os.environ["SECRET_KEY"] = "test"
        os.environ["API_KEY"] = "test"
        os.environ["STORAGE_PATH"] = str(tmp_path / "data")
        config = Config()
        app = FleetOpsApp(config)
        result = app.check_health()
        assert result["status"] == "healthy"
        os.environ.pop("SECRET_KEY", None)
        os.environ.pop("API_KEY", None)
        os.environ.pop("STORAGE_PATH", None)

    def test_get_metrics(self, tmp_path):
        os.environ["SECRET_KEY"] = "test"
        os.environ["API_KEY"] = "test"
        os.environ["STORAGE_PATH"] = str(tmp_path / "data")
        config = Config()
        app = FleetOpsApp(config)
        metrics = app.get_metrics()
        assert "counters" in metrics
        assert "timers" in metrics
        assert "gauges" in metrics
        os.environ.pop("SECRET_KEY", None)
        os.environ.pop("API_KEY", None)
        os.environ.pop("STORAGE_PATH", None)

    def test_handle_error(self, tmp_path):
        os.environ["SECRET_KEY"] = "test"
        os.environ["API_KEY"] = "test"
        os.environ["STORAGE_PATH"] = str(tmp_path / "data")
        config = Config()
        app = FleetOpsApp(config)
        entry = app.handle_error(ValueError("test"), "unit_test")
        assert entry["error_type"] == "ValueError"
        assert entry["context"] == "unit_test"
        os.environ.pop("SECRET_KEY", None)
        os.environ.pop("API_KEY", None)
        os.environ.pop("STORAGE_PATH", None)
