"""Tests for BaseManager."""

import pytest

from fleet_ops.base_manager import BaseManager
from fleet_ops.exceptions import AuthenticationError, RateLimitError, ValidationError


class ConcreteManager(BaseManager):
    COLLECTION_NAME = "test_items"

    def _validate_data(self, data: dict) -> None:
        required = {"name"}
        missing = required - set(data.keys())
        if missing:
            from fleet_ops.exceptions import ValidationError

            raise ValidationError(f"Missing required fields: {missing}")

    def _allowed_fields(self) -> set:
        return {"name", "value"}


class TestBaseManager:
    def test_create(self, tmp_storage, default_config):
        mgr = ConcreteManager(tmp_storage, default_config)
        item = mgr.create({"name": "test"})
        assert item["name"] == "test"
        assert "id" in item
        assert "created_at" in item

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = ConcreteManager(tmp_storage, default_config)
        item = mgr.create({"name": "test"})
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"created_at": "hacked"})
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"status": "hacked"})
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"role": "admin"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = ConcreteManager(tmp_storage, default_config)
        item = mgr.create({"name": "test"})
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_access_denied_no_secret(self, tmp_storage):
        mgr = ConcreteManager(tmp_storage, {"api_key": "k"})
        with pytest.raises(AuthenticationError, match="SECRET_KEY not configured"):
            mgr.list_unbound()

    def test_access_denied_no_api_key(self, tmp_storage):
        mgr = ConcreteManager(tmp_storage, {"secret_key": "s"})
        with pytest.raises(AuthenticationError, match="API_KEY not configured"):
            mgr.list_unbound()

    def test_rate_limit(self, tmp_storage):
        config = {
            "secret_key": "s",
            "api_key": "k",
            "rate_limit_window": 60,
            "rate_limit_max": 2,
        }
        mgr = ConcreteManager(tmp_storage, config)
        mgr.create({"name": "a"})
        mgr.create({"name": "b"})
        with pytest.raises(RateLimitError, match="Rate limit"):
            mgr.create({"name": "c"})

    def test_audit_disabled(self, tmp_storage):
        config = {
            "secret_key": "s",
            "api_key": "k",
            "enable_audit": False,
        }
        mgr = ConcreteManager(tmp_storage, config)
        mgr.create({"name": "test"})
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 0

    def test_audit_enabled(self, tmp_storage, default_config):
        mgr = ConcreteManager(tmp_storage, default_config)
        mgr.create({"name": "test"})
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1

    def test_collection_name_required(self, tmp_storage, default_config):
        mgr = BaseManager(tmp_storage, default_config)
        with pytest.raises(ValueError, match="must set COLLECTION_NAME"):
            mgr._collection_name()

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = ConcreteManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = ConcreteManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent")
