"""Tests for fleet_communication_log."""

import pytest

from fleet_ops.exceptions import NotFoundError, ValidationError
from fleet_ops.fleet_communication_log import FleetCommunicationLogManager


class TestFleetCommunicationLog:
    def test_create(self, tmp_storage, default_config):
        mgr = FleetCommunicationLogManager(tmp_storage, default_config)
        result = mgr.create(
            {"sender_id": "DISP-01", "receiver_id": "DRV-001", "channel": "radio", "message_type": "dispatch"}
        )
        assert result["sender_id"] == "DISP-01"
        assert "id" in result
        assert "created_at" in result

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = FleetCommunicationLogManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"sender_id": "X"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = FleetCommunicationLogManager(tmp_storage, default_config)
        item = mgr.create(
            {"sender_id": "DISP-01", "receiver_id": "DRV-001", "channel": "radio", "message_type": "dispatch"}
        )
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = FleetCommunicationLogManager(tmp_storage, default_config)
        item = mgr.create(
            {"sender_id": "DISP-01", "receiver_id": "DRV-001", "channel": "radio", "message_type": "dispatch"}
        )
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = FleetCommunicationLogManager(tmp_storage, default_config)
        bad_data = dict(
            {"sender_id": "DISP-01", "receiver_id": "DRV-001", "channel": "radio", "message_type": "dispatch"}
        )
        bad_data["sender_id"] = "X" * 150
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(bad_data)

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = FleetCommunicationLogManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = FleetCommunicationLogManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = FleetCommunicationLogManager(tmp_storage, default_config)
        mgr.create({"sender_id": "DISP-01", "receiver_id": "DRV-001", "channel": "radio", "message_type": "dispatch"})
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_mark_read_not_found(self, tmp_storage, default_config):
        mgr = FleetCommunicationLogManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.mark_read("fake-id", 5)
