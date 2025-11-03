"""Tests for fleet_document_management."""

import pytest

from fleet_ops.exceptions import NotFoundError, ValidationError
from fleet_ops.fleet_document_management import FleetDocumentManagementManager


class TestFleetDocumentManagement:
    def test_create(self, tmp_storage, default_config):
        mgr = FleetDocumentManagementManager(tmp_storage, default_config)
        result = mgr.create(
            {"document_type": "insurance", "entity_id": "VH-001", "entity_type": "vehicle", "file_name": "policy.pdf"}
        )
        assert result["document_type"] == "insurance"
        assert "id" in result
        assert "created_at" in result

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = FleetDocumentManagementManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"document_type": "X"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = FleetDocumentManagementManager(tmp_storage, default_config)
        item = mgr.create(
            {"document_type": "insurance", "entity_id": "VH-001", "entity_type": "vehicle", "file_name": "policy.pdf"}
        )
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = FleetDocumentManagementManager(tmp_storage, default_config)
        item = mgr.create(
            {"document_type": "insurance", "entity_id": "VH-001", "entity_type": "vehicle", "file_name": "policy.pdf"}
        )
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = FleetDocumentManagementManager(tmp_storage, default_config)
        bad_data = dict(
            {"document_type": "insurance", "entity_id": "VH-001", "entity_type": "vehicle", "file_name": "policy.pdf"}
        )
        bad_data["document_type"] = "X" * 200
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(bad_data)

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = FleetDocumentManagementManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = FleetDocumentManagementManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = FleetDocumentManagementManager(tmp_storage, default_config)
        mgr.create(
            {"document_type": "insurance", "entity_id": "VH-001", "entity_type": "vehicle", "file_name": "policy.pdf"}
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_mark_expired_not_found(self, tmp_storage, default_config):
        mgr = FleetDocumentManagementManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.mark_expired("fake-id", "Policy lapsed")
