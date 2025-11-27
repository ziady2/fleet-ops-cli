"""Tests for fleet integration manager."""

import pytest

from fleet_ops.exceptions import NotFoundError, ValidationError
from fleet_ops.fleet_integration import FleetIntegrationManager


class TestFleetIntegration:
    def test_create_integration(self, tmp_storage, default_config):
        mgr = FleetIntegrationManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "integration_name": "GPS Provider",
                "system_type": "telematics",
                "endpoint_url": "https://api.gps.co",
            }
        )
        assert item["integration_name"] == "GPS Provider"
        assert "id" in item

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = FleetIntegrationManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"integration_name": "X"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = FleetIntegrationManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "integration_name": "GPS",
                "system_type": "telematics",
                "endpoint_url": "https://x.co",
            }
        )
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = FleetIntegrationManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "integration_name": "GPS",
                "system_type": "telematics",
                "endpoint_url": "https://x.co",
            }
        )
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = FleetIntegrationManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(
                {
                    "integration_name": "X" * 300,
                    "system_type": "telematics",
                    "endpoint_url": "https://x.co",
                }
            )

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = FleetIntegrationManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = FleetIntegrationManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = FleetIntegrationManager(tmp_storage, default_config)
        mgr.create(
            {
                "integration_name": "GPS",
                "system_type": "telematics",
                "endpoint_url": "https://x.co",
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_toggle_integration_not_found(self, tmp_storage, default_config):
        mgr = FleetIntegrationManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.toggle_integration("fake-id", False)
