"""Tests for fleet data governance manager."""

import pytest

from fleet_ops.exceptions import NotFoundError, ValidationError
from fleet_ops.fleet_data_governance import FleetDataGovernanceManager


class TestFleetDataGovernance:
    def test_create(self, tmp_storage, default_config):
        mgr = FleetDataGovernanceManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "data_category": "Driver PII",
                "data_owner": "HR Department",
                "classification": "confidential",
            }
        )
        assert "id" in item
        assert "created_at" in item

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = FleetDataGovernanceManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"data_category": "X"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = FleetDataGovernanceManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "data_category": "Driver PII",
                "data_owner": "HR Department",
                "classification": "confidential",
            }
        )
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = FleetDataGovernanceManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "data_category": "Driver PII",
                "data_owner": "HR Department",
                "classification": "confidential",
            }
        )
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = FleetDataGovernanceManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(
                {
                    "data_category": "X" * 500,
                    "data_owner": "HR Department",
                    "classification": "confidential",
                }
            )

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = FleetDataGovernanceManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = FleetDataGovernanceManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = FleetDataGovernanceManager(tmp_storage, default_config)
        mgr.create(
            {
                "data_category": "Driver PII",
                "data_owner": "HR Department",
                "classification": "confidential",
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_update_classification_not_found(self, tmp_storage, default_config):
        mgr = FleetDataGovernanceManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.update_classification("fake-id", "restricted")
