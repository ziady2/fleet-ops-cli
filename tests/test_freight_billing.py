import pytest

from fleet_ops.exceptions import (
    AuthenticationError,
    NotFoundError,
    ValidationError,
)
from fleet_ops.freight_billing import FreightBillingManager


class TestFreightBilling:
    def test_create(self, tmp_storage, default_config):
        mgr = FreightBillingManager(tmp_storage, default_config)
        inv = mgr.create(
            {
                "invoice_number": "INV-001",
                "customer_id": "CUST-001",
                "amount": 2500.0,
                "billing_date": "2025-04-01",
            }
        )
        assert inv["invoice_number"] == "INV-001"
        assert "id" in inv
        assert "created_at" in inv

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = FreightBillingManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"invoice_number": "X"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = FreightBillingManager(tmp_storage, default_config)
        inv = mgr.create(
            {
                "invoice_number": "INV-001",
                "customer_id": "CUST-001",
                "amount": 2500.0,
                "billing_date": "2025-04-01",
            }
        )
        with pytest.raises(ValueError, match="protected"):
            mgr.update(inv["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = FreightBillingManager(tmp_storage, default_config)
        inv = mgr.create(
            {
                "invoice_number": "INV-001",
                "customer_id": "CUST-001",
                "amount": 2500.0,
                "billing_date": "2025-04-01",
            }
        )
        with pytest.raises(ValueError, match="Unknown"):
            mgr.update(inv["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = FreightBillingManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(
                {
                    "invoice_number": "X" * 150,
                    "customer_id": "CUST-001",
                    "amount": 2500.0,
                    "billing_date": "2025-04-01",
                }
            )

    def test_mark_paid(self, tmp_storage, default_config):
        mgr = FreightBillingManager(tmp_storage, default_config)
        inv = mgr.create(
            {
                "invoice_number": "INV-001",
                "customer_id": "CUST-001",
                "amount": 2500.0,
                "billing_date": "2025-04-01",
            }
        )
        result = mgr.mark_paid(inv["id"], "bank_transfer")
        assert result["payment_status"] == "paid"

    def test_mark_paid_not_found(self, tmp_storage, default_config):
        mgr = FreightBillingManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.mark_paid("fake-id", "bank_transfer")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = FreightBillingManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = FreightBillingManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = FreightBillingManager(tmp_storage, default_config)
        mgr.create(
            {
                "invoice_number": "INV-001",
                "customer_id": "CUST-001",
                "amount": 2500.0,
                "billing_date": "2025-04-01",
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_get(self, tmp_storage, default_config):
        mgr = FreightBillingManager(tmp_storage, default_config)
        inv = mgr.create(
            {
                "invoice_number": "INV-001",
                "customer_id": "CUST-001",
                "amount": 2500.0,
                "billing_date": "2025-04-01",
            }
        )
        found = mgr.get(inv["id"])
        assert found is not None
        assert found["id"] == inv["id"]

    def test_get_not_found(self, tmp_storage, default_config):
        mgr = FreightBillingManager(tmp_storage, default_config)
        assert mgr.get("nonexistent") is None

    def test_delete(self, tmp_storage, default_config):
        mgr = FreightBillingManager(tmp_storage, default_config)
        inv = mgr.create(
            {
                "invoice_number": "INV-001",
                "customer_id": "CUST-001",
                "amount": 2500.0,
                "billing_date": "2025-04-01",
            }
        )
        assert mgr.delete(inv["id"]) is True
        assert mgr.get(inv["id"]) is None

    def test_access_denied(self, tmp_storage):
        mgr = FreightBillingManager(tmp_storage, {})
        with pytest.raises(AuthenticationError):
            mgr.list_items()

    def test_list_items(self, tmp_storage, default_config):
        mgr = FreightBillingManager(tmp_storage, default_config)
        mgr.create(
            {
                "invoice_number": "INV-001",
                "customer_id": "CUST-001",
                "amount": 2500.0,
                "billing_date": "2025-04-01",
            }
        )
        items = mgr.list_items()
        assert len(items) == 1
