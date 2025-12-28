import pytest

from fleet_ops.config import Config
from fleet_ops.exceptions import ConfigurationError


class TestConfig:
    def test_defaults(self):
        cfg = Config()
        assert cfg.storage_path == "./data"
        assert cfg.log_level == "INFO"
        assert cfg.page_size == 50
        assert cfg.max_page_size == 200
        assert cfg.max_string_length == 500
        assert cfg.rate_limit_window == 60
        assert cfg.rate_limit_max == 100
        assert cfg.enable_audit is True
        assert cfg.enable_metrics is True
        assert cfg.backup_enabled is False
        assert cfg.backup_interval == 3600

    def test_env_override(self, monkeypatch):
        monkeypatch.setenv("SECRET_KEY", "s")
        monkeypatch.setenv("API_KEY", "a")
        monkeypatch.setenv("STORAGE_PATH", "/tmp/test")
        monkeypatch.setenv("LOG_LEVEL", "DEBUG")
        monkeypatch.setenv("LOG_FILE", "test.log")
        monkeypatch.setenv("PAGE_SIZE", "25")
        monkeypatch.setenv("RATE_LIMIT_WINDOW", "30")
        monkeypatch.setenv("RATE_LIMIT_MAX", "50")
        monkeypatch.setenv("ENABLE_AUDIT", "false")
        monkeypatch.setenv("ENABLE_METRICS", "false")
        monkeypatch.setenv("BACKUP_ENABLED", "true")
        monkeypatch.setenv("BACKUP_INTERVAL", "7200")
        cfg = Config()
        assert cfg.secret_key == "s"
        assert cfg.api_key == "a"
        assert cfg.storage_path == "/tmp/test"
        assert cfg.page_size == 25
        assert cfg.enable_audit is False
        assert cfg.backup_enabled is True

    def test_validate_missing_secret(self):
        cfg = Config()
        with pytest.raises(ConfigurationError, match="SECRET_KEY"):
            cfg.validate()

    def test_validate_missing_api_key(self, monkeypatch):
        monkeypatch.setenv("SECRET_KEY", "s")
        cfg = Config()
        with pytest.raises(ConfigurationError, match="API_KEY"):
            cfg.validate()

    def test_validate_bad_page_size(self, monkeypatch):
        monkeypatch.setenv("SECRET_KEY", "s")
        monkeypatch.setenv("API_KEY", "a")
        monkeypatch.setenv("PAGE_SIZE", "0")
        cfg = Config()
        with pytest.raises(ConfigurationError, match="PAGE_SIZE"):
            cfg.validate()

    def test_validate_bad_rate_window(self, monkeypatch):
        monkeypatch.setenv("SECRET_KEY", "s")
        monkeypatch.setenv("API_KEY", "a")
        monkeypatch.setenv("RATE_LIMIT_WINDOW", "0")
        cfg = Config()
        with pytest.raises(ConfigurationError, match="RATE_LIMIT_WINDOW"):
            cfg.validate()

    def test_validate_bad_rate_max(self, monkeypatch):
        monkeypatch.setenv("SECRET_KEY", "s")
        monkeypatch.setenv("API_KEY", "a")
        monkeypatch.setenv("RATE_LIMIT_MAX", "0")
        cfg = Config()
        with pytest.raises(ConfigurationError, match="RATE_LIMIT_MAX"):
            cfg.validate()

    def test_validate_success(self, monkeypatch):
        monkeypatch.setenv("SECRET_KEY", "s")
        monkeypatch.setenv("API_KEY", "a")
        cfg = Config()
        cfg.validate()

    def test_to_dict(self, monkeypatch):
        monkeypatch.setenv("SECRET_KEY", "s")
        monkeypatch.setenv("API_KEY", "a")
        cfg = Config()
        d = cfg.to_dict()
        assert d["secret_key"] == "s"
        assert d["api_key"] == "a"
        assert "page_size" in d
        assert "backup_interval" in d
