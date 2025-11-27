"""Tests for FleetOpsApp."""

import os

import pytest

from fleet_ops.config import Config
from fleet_ops.main import FleetOpsApp


@pytest.fixture(autouse=True)
def _clean_env():
    """Ensure SECRET_KEY/API_KEY/STORAGE_PATH never leak between tests."""
    old = {k: os.environ.pop(k, None) for k in ("SECRET_KEY", "API_KEY", "STORAGE_PATH")}
    yield
    for k, v in old.items():
        if v is not None:
            os.environ[k] = v
        else:
            os.environ.pop(k, None)


def _make_app(tmp_path):
    os.environ["SECRET_KEY"] = "test"
    os.environ["API_KEY"] = "test"
    os.environ["STORAGE_PATH"] = str(tmp_path / "data")
    config = Config()
    return FleetOpsApp(config)


class TestFleetOpsApp:
    def test_init(self, tmp_path):
        app = _make_app(tmp_path)
        assert app.config is not None
        assert app.storage is not None
        assert app.metrics is not None
        assert app.error_tracker is not None
        assert app.health_checker is not None

    def test_check_health(self, tmp_path):
        app = _make_app(tmp_path)
        result = app.check_health()
        assert result["status"] == "healthy"

    def test_get_metrics(self, tmp_path):
        app = _make_app(tmp_path)
        metrics = app.get_metrics()
        assert "counters" in metrics
        assert "timers" in metrics
        assert "gauges" in metrics

    def test_handle_error(self, tmp_path):
        app = _make_app(tmp_path)
        entry = app.handle_error(ValueError("test"), "unit_test")
        assert entry["error_type"] == "ValueError"
        assert "message" not in entry
        assert "traceback_summary" in entry
