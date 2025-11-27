"""Tests for fleet_sustainability module."""

import pytest

from fleet_ops.fleet_sustainability import FleetSustainabilityManager
from fleet_ops.exceptions import NotFoundError, ValidationError


class TestFleetSustainabilityManager:
    def test_create(self, tmp_storage, default_config):
        mgr = FleetSustainabilityManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "initiative_name": "solar",
                "category": "energy",
                "start_date": "2024-01-01",
            }
        )
        assert "id" in item
        assert "created_at" in item

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = FleetSustainabilityManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = FleetSustainabilityManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "initiative_name": "solar",
                "category": "energy",
                "start_date": "2024-01-01",
            }
        )
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = FleetSustainabilityManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "initiative_name": "solar",
                "category": "energy",
                "start_date": "2024-01-01",
            }
        )
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = FleetSustainabilityManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(
                {
                    "initiative_name": "X" * 400,
                    "category": "energy",
                    "start_date": "2024-01-01",
                }
            )

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = FleetSustainabilityManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_pagination(self, tmp_storage, default_config):
        mgr = FleetSustainabilityManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = FleetSustainabilityManager(tmp_storage, default_config)
        mgr.create(
            {
                "initiative_name": "solar",
                "category": "energy",
                "start_date": "2024-01-01",
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_mark_completed_not_found(self, tmp_storage, default_config):
        mgr = FleetSustainabilityManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.mark_completed("fake-id")
