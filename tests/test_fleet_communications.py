"""Tests for FleetCommunicationsManager."""

import pytest

from fleet_ops.exceptions import NotFoundError, ValidationError
from fleet_ops.fleet_communications import FleetCommunicationsManager


class TestFleetCommunicationsManager:
    def test_create(self, tmp_storage, default_config):
        mgr = FleetCommunicationsManager(tmp_storage, default_config)
        item = mgr.create({"message_type": "t-message_", "recipient_id": "t-recipien", "sender_id": "t-sender_i"})
        assert "id" in item
        assert "created_at" in item

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = FleetCommunicationsManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"message_type": "x"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = FleetCommunicationsManager(tmp_storage, default_config)
        item = mgr.create({"message_type": "t-message_", "recipient_id": "t-recipien", "sender_id": "t-sender_i"})
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = FleetCommunicationsManager(tmp_storage, default_config)
        item = mgr.create({"message_type": "t-message_", "recipient_id": "t-recipien", "sender_id": "t-sender_i"})
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = FleetCommunicationsManager(tmp_storage, default_config)
        data = {"message_type": "t-message_", "recipient_id": "t-recipien", "sender_id": "t-sender_i"}
        data["sender_id"] = "X" * 110
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(data)

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = FleetCommunicationsManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_pagination(self, tmp_storage, default_config):
        mgr = FleetCommunicationsManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = FleetCommunicationsManager(tmp_storage, default_config)
        mgr.create({"message_type": "t-message_", "recipient_id": "t-recipien", "sender_id": "t-sender_i"})
        audits = tmp_storage.load("audit_log")
        assert len(audits) >= 1

    def test_acknowledge_message_not_found(self, tmp_storage, default_config):
        mgr = FleetCommunicationsManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.acknowledge_message("fake-id")
