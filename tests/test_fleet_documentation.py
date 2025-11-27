"""Tests for FleetDocumentationManager."""

import pytest

from fleet_ops.fleet_documentation import FleetDocumentationManager
from fleet_ops.exceptions import NotFoundError, ValidationError


class TestFleetDocumentationManager:
    def test_create(self, tmp_storage, default_config):
        mgr = FleetDocumentationManager(tmp_storage, default_config)
        item = mgr.create({"document_name": "t-document", "document_type": "t-document", "owner_id": "t-owner_id"})
        assert "id" in item
        assert "created_at" in item

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = FleetDocumentationManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"document_name": "x"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = FleetDocumentationManager(tmp_storage, default_config)
        item = mgr.create({"document_name": "t-document", "document_type": "t-document", "owner_id": "t-owner_id"})
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = FleetDocumentationManager(tmp_storage, default_config)
        item = mgr.create({"document_name": "t-document", "document_type": "t-document", "owner_id": "t-owner_id"})
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = FleetDocumentationManager(tmp_storage, default_config)
        data = {"document_name": "t-document", "document_type": "t-document", "owner_id": "t-owner_id"}
        data["document_name"] = "X" * 310
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(data)

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = FleetDocumentationManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_pagination(self, tmp_storage, default_config):
        mgr = FleetDocumentationManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = FleetDocumentationManager(tmp_storage, default_config)
        mgr.create({"document_name": "t-document", "document_type": "t-document", "owner_id": "t-owner_id"})
        audits = tmp_storage.load("audit_log")
        assert len(audits) >= 1

    def test_approve_document_not_found(self, tmp_storage, default_config):
        mgr = FleetDocumentationManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.approve_document("fake-id", "admin")
