"""Tests for freight billing workflows."""

import pytest

from fleet_ops.exceptions import NotFoundError, ValidationError
from fleet_ops.freight_billing import FreightBillingManager
from fleet_ops.freight_billing_workflows import (
    archive_invoice,
    batch_create_invoices,
    bulk_update_invoices,
    cleanup_old_invoices,
    export_invoices_report,
    find_duplicate_invoices,
    restore_invoice,
    search_invoices,
)


class TestBatchCreate:
    def test_success(self, tmp_storage, default_config):
        mgr = FreightBillingManager(tmp_storage, default_config)
        items = [
            {"amount": "val0", "billing_date": "val1", "customer_id": "val2", "invoice_number": "val3"},
            {"amount": "val0b", "billing_date": "val1b", "customer_id": "val2b", "invoice_number": "val3b"},
        ]
        result = batch_create_invoices(mgr, items)
        assert len(result["created"]) == 2
        assert result["errors"] == []

    def test_partial_failure(self, tmp_storage, default_config):
        mgr = FreightBillingManager(tmp_storage, default_config)
        items = [{"amount": "val", "billing_date": "val", "customer_id": "val", "invoice_number": "val"}, {}]
        result = batch_create_invoices(mgr, items)
        assert len(result["created"]) == 1
        assert len(result["errors"]) == 1


class TestArchiveRestore:
    def test_archive(self, tmp_storage, default_config):
        mgr = FreightBillingManager(tmp_storage, default_config)
        item = mgr.create({"amount": "v", "billing_date": "v", "customer_id": "v", "invoice_number": "v"})
        result = archive_invoice(mgr, item["id"], reason="test")
        assert result["archived"] is True

    def test_archive_not_found(self, tmp_storage, default_config):
        mgr = FreightBillingManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            archive_invoice(mgr, "nonexistent")

    def test_restore(self, tmp_storage, default_config):
        mgr = FreightBillingManager(tmp_storage, default_config)
        item = mgr.create({"amount": "v", "billing_date": "v", "customer_id": "v", "invoice_number": "v"})
        archive_invoice(mgr, item["id"])
        result = restore_invoice(mgr, item["id"])
        assert result["archived"] is False

    def test_restore_not_archived(self, tmp_storage, default_config):
        mgr = FreightBillingManager(tmp_storage, default_config)
        item = mgr.create({"amount": "v", "billing_date": "v", "customer_id": "v", "invoice_number": "v"})
        with pytest.raises(ValidationError):
            restore_invoice(mgr, item["id"])


class TestBulkUpdate:
    def test_bulk(self, tmp_storage, default_config):
        mgr = FreightBillingManager(tmp_storage, default_config)
        item = mgr.create({"amount": "v", "billing_date": "v", "customer_id": "v", "invoice_number": "v"})
        result = bulk_update_invoices(mgr, [{"id": item["id"], "data": {}}])
        assert len(result["updated"]) == 1


class TestSearch:
    def test_search(self, tmp_storage, default_config):
        mgr = FreightBillingManager(tmp_storage, default_config)
        mgr.create({"amount": "v", "billing_date": "v", "customer_id": "v", "invoice_number": "v"})
        result = search_invoices(mgr, {"amount": "v"})
        assert len(result) == 1


class TestDuplicates:
    def test_find(self, tmp_storage, default_config):
        mgr = FreightBillingManager(tmp_storage, default_config)
        mgr.create({"amount": "same", "billing_date": "same", "customer_id": "same", "invoice_number": "same"})
        mgr.create({"amount": "same", "billing_date": "same", "customer_id": "same", "invoice_number": "same"})
        result = find_duplicate_invoices(mgr, "amount")
        assert len(result) >= 1


class TestExport:
    def test_json_export(self, tmp_storage, default_config):
        mgr = FreightBillingManager(tmp_storage, default_config)
        mgr.create({"amount": "v", "billing_date": "v", "customer_id": "v", "invoice_number": "v"})
        result = export_invoices_report(mgr, "json")
        assert "v" in result

    def test_summary_export(self, tmp_storage, default_config):
        mgr = FreightBillingManager(tmp_storage, default_config)
        mgr.create({"amount": "v", "billing_date": "v", "customer_id": "v", "invoice_number": "v"})
        result = export_invoices_report(mgr, "summary")
        assert "Total" in result

    def test_invalid_format(self, tmp_storage, default_config):
        mgr = FreightBillingManager(tmp_storage, default_config)
        with pytest.raises(ValidationError):
            export_invoices_report(mgr, "xml")


class TestCleanup:
    def test_cleanup(self, tmp_storage, default_config):
        mgr = FreightBillingManager(tmp_storage, default_config)
        mgr.create(
            {
                "amount": "v",
                "billing_date": "v",
                "customer_id": "v",
                "invoice_number": "v",
                "invoice_date": "2020-01-01",
            }
        )
        result = cleanup_old_invoices(mgr, "2023-01-01")
        assert result["deleted"] == 1
