"""Tests for ServiceContractsManager."""

import pytest

from fleet_ops.exceptions import NotFoundError, ValidationError
from fleet_ops.service_contracts import ServiceContractsManager


class TestServiceContractsManager:
    def test_create(self, tmp_storage, default_config):
        mgr = ServiceContractsManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "contract_number": "test-contract_number",
                "provider": "test-provider",
                "service_type": "test-service_type",
                "start_date": "test-start_date",
            }
        )
        assert "id" in item
        assert "created_at" in item

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = ServiceContractsManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"contract_number": "x"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = ServiceContractsManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "contract_number": "test-contract_number",
                "provider": "test-provider",
                "service_type": "test-service_type",
                "start_date": "test-start_date",
            }
        )
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = ServiceContractsManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "contract_number": "test-contract_number",
                "provider": "test-provider",
                "service_type": "test-service_type",
                "start_date": "test-start_date",
            }
        )
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = ServiceContractsManager(tmp_storage, default_config)
        data = {
            "contract_number": "test-contract_number",
            "provider": "test-provider",
            "service_type": "test-service_type",
            "start_date": "test-start_date",
        }
        data["contract_number"] = "X" * 60
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(data)

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = ServiceContractsManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = ServiceContractsManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = ServiceContractsManager(tmp_storage, default_config)
        mgr.create(
            {
                "contract_number": "test-contract_number",
                "provider": "test-provider",
                "service_type": "test-service_type",
                "start_date": "test-start_date",
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) >= 1
        assert audits[0]["action"] == "create"

    def test_access_denied(self, tmp_storage):
        mgr = ServiceContractsManager(tmp_storage, {})
        from fleet_ops.exceptions import AuthenticationError

        with pytest.raises(AuthenticationError):
            mgr.create(
                {
                    "contract_number": "test-contract_number",
                    "provider": "test-provider",
                    "service_type": "test-service_type",
                    "start_date": "test-start_date",
                }
            )

    def test_contract_cost_summary(self, tmp_storage, default_config):
        mgr = ServiceContractsManager(tmp_storage, default_config)
        mgr.create(
            {
                "contract_number": "test-contract_number",
                "provider": "test-provider",
                "service_type": "test-service_type",
                "start_date": "test-start_date",
            }
        )
        result = mgr.contract_cost_summary()
        assert result is not None

    def test_renew_contract_not_found(self, tmp_storage, default_config):
        mgr = ServiceContractsManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.renew_contract("fake-id", "2030-01-01", 5000.0)
