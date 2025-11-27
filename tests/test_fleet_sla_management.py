"""Tests for fleet sla management manager."""

import pytest

from fleet_ops.exceptions import NotFoundError, ValidationError
from fleet_ops.fleet_sla_management import FleetSlaManagementManager


class TestFleetSlaManagement:
    def test_create(self, tmp_storage, default_config):
        mgr = FleetSlaManagementManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "sla_name": "Express Delivery SLA",
                "customer_id": "C-001",
                "service_level": "premium",
            }
        )
        assert "id" in item
        assert "created_at" in item

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = FleetSlaManagementManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"sla_name": "X"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = FleetSlaManagementManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "sla_name": "Express Delivery SLA",
                "customer_id": "C-001",
                "service_level": "premium",
            }
        )
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = FleetSlaManagementManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "sla_name": "Express Delivery SLA",
                "customer_id": "C-001",
                "service_level": "premium",
            }
        )
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = FleetSlaManagementManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(
                {
                    "sla_name": "X" * 500,
                    "customer_id": "C-001",
                    "service_level": "premium",
                }
            )

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = FleetSlaManagementManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = FleetSlaManagementManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = FleetSlaManagementManager(tmp_storage, default_config)
        mgr.create(
            {
                "sla_name": "Express Delivery SLA",
                "customer_id": "C-001",
                "service_level": "premium",
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_record_breach_not_found(self, tmp_storage, default_config):
        mgr = FleetSlaManagementManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.record_breach("fake-id", 500.0)
