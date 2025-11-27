import pytest

from fleet_ops.base_manager import BaseManager
from fleet_ops.metrics import MetricsRegistry
from fleet_ops.storage import Storage


@pytest.fixture(autouse=True)
def _clear_shared_state():
    BaseManager._rate_limit_timestamps.clear()
    MetricsRegistry.reset_instance()


@pytest.fixture
def tmp_storage(tmp_path):
    return Storage(str(tmp_path / "data"))


@pytest.fixture
def default_config():
    return {
        "secret_key": "test-secret-key-12345",
        "api_key": "test-api-key-67890",
        "rate_limit_window": 60,
        "rate_limit_max": 1000,
    }
