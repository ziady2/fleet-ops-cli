"""Tests for fleet audit trail manager."""

import pytest

from fleet_ops.exceptions import NotFoundError, ValidationError
from fleet_ops.fleet_audit_trail import FleetAuditTrailManager


class TestFleetAuditTrail:
    def test_create_event(self, tmp_storage, default_config):
        mgr = FleetAuditTrailManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "event_type": "data_modification",
                "entity_type": "vehicle",
                "entity_id": "v-001",
            }
        )
        assert item["event_type"] == "data_modification"
        assert "id" in item

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = FleetAuditTrailManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"event_type": "X"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = FleetAuditTrailManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "event_type": "access",
                "entity_type": "driver",
                "entity_id": "d-001",
            }
        )
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = FleetAuditTrailManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "event_type": "access",
                "entity_type": "driver",
                "entity_id": "d-001",
            }
        )
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = FleetAuditTrailManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(
                {
                    "event_type": "X" * 200,
                    "entity_type": "vehicle",
                    "entity_id": "v-001",
                }
            )

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = FleetAuditTrailManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = FleetAuditTrailManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = FleetAuditTrailManager(tmp_storage, default_config)
        mgr.create(
            {
                "event_type": "access",
                "entity_type": "driver",
                "entity_id": "d-001",
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_flag_event_not_found(self, tmp_storage, default_config):
        mgr = FleetAuditTrailManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.flag_event("fake-id", "high")
