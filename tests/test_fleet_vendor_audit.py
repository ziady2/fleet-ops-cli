"""Tests for fleet_vendor_audit."""

import pytest

from fleet_ops.fleet_vendor_audit import FleetVendorAuditManager
from fleet_ops.exceptions import NotFoundError, ValidationError


class TestFleetVendorAudit:
    def test_create(self, tmp_storage, default_config):
        mgr = FleetVendorAuditManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "vendor_id": "VND-001",
                "audit_type": "annual",
                "audit_date": "2024-06-15",
            }
        )
        assert item["vendor_id"] == "VND-001"
        assert "id" in item
        assert "created_at" in item

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = FleetVendorAuditManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"vendor_id": "VND-001"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = FleetVendorAuditManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "vendor_id": "VND-001",
                "audit_type": "annual",
                "audit_date": "2024-06-15",
            }
        )
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = FleetVendorAuditManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "vendor_id": "VND-001",
                "audit_type": "annual",
                "audit_date": "2024-06-15",
            }
        )
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = FleetVendorAuditManager(tmp_storage, default_config)
        bad_data = {
            "vendor_id": "VND-001",
            "audit_type": "annual",
            "audit_date": "2024-06-15",
        }
        bad_data["vendor_id"] = "X" * 500
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(bad_data)

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = FleetVendorAuditManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = FleetVendorAuditManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = FleetVendorAuditManager(tmp_storage, default_config)
        mgr.create(
            {
                "vendor_id": "VND-001",
                "audit_type": "annual",
                "audit_date": "2024-06-15",
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_close_audit_not_found(self, tmp_storage, default_config):
        mgr = FleetVendorAuditManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.close_audit("fake-id", 90.0)
