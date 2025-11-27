import pytest

from fleet_ops.communication_log import CommunicationLogManager
from fleet_ops.exceptions import ValidationError


class TestCommunicationLog:
    def test_create(self, tmp_storage, default_config):
        mgr = CommunicationLogManager(tmp_storage, default_config)
        result = mgr.create(
            {
                "channel": "test_channel",
                "recipient_id": "test_recipient_id",
                "sender_id": "test_sender_id",
                "subject": "test_subject",
            }
        )
        assert "id" in result
        assert "created_at" in result

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = CommunicationLogManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"name": "x"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = CommunicationLogManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "channel": "test_channel",
                "recipient_id": "test_recipient_id",
                "sender_id": "test_sender_id",
                "subject": "test_subject",
            }
        )
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = CommunicationLogManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "channel": "test_channel",
                "recipient_id": "test_recipient_id",
                "sender_id": "test_sender_id",
                "subject": "test_subject",
            }
        )
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = CommunicationLogManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(
                {
                    "channel": "XXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX",
                    "recipient_id": "test_recipient_id",
                    "sender_id": "test_sender_id",
                    "subject": "test_subject",
                }
            )

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = CommunicationLogManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_list_items(self, tmp_storage, default_config):
        mgr = CommunicationLogManager(tmp_storage, default_config)
        mgr.create(
            {
                "channel": "test_channel",
                "recipient_id": "test_recipient_id",
                "sender_id": "test_sender_id",
                "subject": "test_subject",
            }
        )
        result = mgr.list_items()
        assert len(result) == 1

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = CommunicationLogManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = CommunicationLogManager(tmp_storage, default_config)
        mgr.create(
            {
                "channel": "test_channel",
                "recipient_id": "test_recipient_id",
                "sender_id": "test_sender_id",
                "subject": "test_subject",
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_get(self, tmp_storage, default_config):
        mgr = CommunicationLogManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "channel": "test_channel",
                "recipient_id": "test_recipient_id",
                "sender_id": "test_sender_id",
                "subject": "test_subject",
            }
        )
        found = mgr.get(item["id"])
        assert found["id"] == item["id"]

    def test_get_not_found(self, tmp_storage, default_config):
        mgr = CommunicationLogManager(tmp_storage, default_config)
        assert mgr.get("nonexistent") is None

    def test_access_denied(self, tmp_storage):
        mgr = CommunicationLogManager(tmp_storage, {})
        from fleet_ops.exceptions import AuthenticationError

        with pytest.raises(AuthenticationError):
            mgr.list_unbound()
