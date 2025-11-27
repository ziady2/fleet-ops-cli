"""Tests for fleet operations center manager."""

import pytest

from fleet_ops.exceptions import NotFoundError, ValidationError
from fleet_ops.fleet_operations_center import FleetOperationsCenterManager


class TestFleetOperationsCenter:
    def test_create_event(self, tmp_storage, default_config):
        mgr = FleetOperationsCenterManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "event_name": "Road closure I-95",
                "event_category": "traffic",
                "reported_by": "dispatcher-01",
            }
        )
        assert item["event_name"] == "Road closure I-95"
        assert "id" in item

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = FleetOperationsCenterManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"event_name": "X"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = FleetOperationsCenterManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "event_name": "Accident",
                "event_category": "safety",
                "reported_by": "ops-01",
            }
        )
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = FleetOperationsCenterManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "event_name": "Accident",
                "event_category": "safety",
                "reported_by": "ops-01",
            }
        )
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = FleetOperationsCenterManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(
                {
                    "event_name": "X" * 400,
                    "event_category": "safety",
                    "reported_by": "ops-01",
                }
            )

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = FleetOperationsCenterManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = FleetOperationsCenterManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = FleetOperationsCenterManager(tmp_storage, default_config)
        mgr.create(
            {
                "event_name": "Accident",
                "event_category": "safety",
                "reported_by": "ops-01",
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_resolve_event_not_found(self, tmp_storage, default_config):
        mgr = FleetOperationsCenterManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.resolve_event("fake-id", "Resolved via detour")
