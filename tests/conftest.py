import pytest

from fleet_ops.storage import Storage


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

