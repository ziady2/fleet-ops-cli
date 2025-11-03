"""Tests for fleet_contract_billing."""

import pytest

from fleet_ops.exceptions import NotFoundError, ValidationError
from fleet_ops.fleet_contract_billing import FleetContractBillingManager


class TestFleetContractBilling:
    def test_create(self, tmp_storage, default_config):
        mgr = FleetContractBillingManager(tmp_storage, default_config)
        result = mgr.create(
            {"contract_id": "CTR-001", "client_name": "Acme Corp", "billing_period": "2024-Q1", "total_amount": 15000.0}
        )
        assert result["contract_id"] == "CTR-001"
        assert "id" in result
        assert "created_at" in result

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = FleetContractBillingManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"contract_id": "X"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = FleetContractBillingManager(tmp_storage, default_config)
        item = mgr.create(
            {"contract_id": "CTR-001", "client_name": "Acme Corp", "billing_period": "2024-Q1", "total_amount": 15000.0}
        )
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = FleetContractBillingManager(tmp_storage, default_config)
        item = mgr.create(
            {"contract_id": "CTR-001", "client_name": "Acme Corp", "billing_period": "2024-Q1", "total_amount": 15000.0}
        )
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = FleetContractBillingManager(tmp_storage, default_config)
        bad_data = dict(
            {"contract_id": "CTR-001", "client_name": "Acme Corp", "billing_period": "2024-Q1", "total_amount": 15000.0}
        )
        bad_data["contract_id"] = "X" * 150
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(bad_data)

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = FleetContractBillingManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = FleetContractBillingManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = FleetContractBillingManager(tmp_storage, default_config)
        mgr.create(
            {"contract_id": "CTR-001", "client_name": "Acme Corp", "billing_period": "2024-Q1", "total_amount": 15000.0}
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_mark_paid_not_found(self, tmp_storage, default_config):
        mgr = FleetContractBillingManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.mark_paid("fake-id", "bank_transfer")
