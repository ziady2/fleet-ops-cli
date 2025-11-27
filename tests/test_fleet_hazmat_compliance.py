"""Tests for fleet hazmat compliance."""

import pytest

from fleet_ops.fleet_hazmat_compliance import FleetHazmatComplianceManager
from fleet_ops.exceptions import NotFoundError, ValidationError


class TestFleetHazmatCompliance:
    def test_create(self, tmp_storage, default_config):
        mgr = FleetHazmatComplianceManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "shipment_id": "SH-001",
                "un_number": "UN1203",
                "hazard_class": "3",
            }
        )
        assert item["un_number"] == "UN1203"
        assert "id" in item

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = FleetHazmatComplianceManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"shipment_id": "SH-001"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = FleetHazmatComplianceManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "shipment_id": "SH-001",
                "un_number": "UN1203",
                "hazard_class": "3",
            }
        )
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = FleetHazmatComplianceManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "shipment_id": "SH-001",
                "un_number": "UN1203",
                "hazard_class": "3",
            }
        )
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = FleetHazmatComplianceManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(
                {
                    "shipment_id": "S" * 200,
                    "un_number": "UN1203",
                    "hazard_class": "3",
                }
            )

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = FleetHazmatComplianceManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = FleetHazmatComplianceManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = FleetHazmatComplianceManager(tmp_storage, default_config)
        mgr.create(
            {
                "shipment_id": "SH-001",
                "un_number": "UN1203",
                "hazard_class": "3",
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_approve_documentation_not_found(self, tmp_storage, default_config):
        mgr = FleetHazmatComplianceManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.approve_documentation("fake-id")
