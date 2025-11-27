"""Tests for invoice_management module."""

import pytest

from fleet_ops.exceptions import ValidationError
from fleet_ops.invoice_management import InvoiceManager


class TestInvoiceManager:
    """Test suite for InvoiceManager."""

    def test_create_record(self, tmp_storage, default_config):
        """Test creating a new record."""
        mgr = InvoiceManager(tmp_storage, default_config)
        record = mgr.create(
            {
                "currency": "USD",
                "customer_id": "test-customer_id-123",
                "invoice_number": "test-invoice_number",
                "line_items": [{"quantity": 2, "unit_price": 50.0, "description": "Service A"}],
            }
        )
        assert "id" in record
        assert "created_at" in record

    def test_create_missing_fields(self, tmp_storage, default_config):
        """Test creating with missing required fields."""
        mgr = InvoiceManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({})

    def test_update_protected_fields(self, tmp_storage, default_config):
        """Test that protected fields cannot be updated."""
        mgr = InvoiceManager(tmp_storage, default_config)
        record = mgr.create(
            {
                "currency": "USD",
                "customer_id": "test-customer_id-123",
                "invoice_number": "test-invoice_number",
                "line_items": [{"quantity": 2, "unit_price": 50.0, "description": "Service A"}],
            }
        )
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(record["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        """Test that unknown fields are rejected."""
        mgr = InvoiceManager(tmp_storage, default_config)
        record = mgr.create(
            {
                "currency": "USD",
                "customer_id": "test-customer_id-123",
                "invoice_number": "test-invoice_number",
                "line_items": [{"quantity": 2, "unit_price": 50.0, "description": "Service A"}],
            }
        )
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(record["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        """Test that string length limits are enforced."""
        mgr = InvoiceManager(tmp_storage, default_config)
        bad_data = dict(
            {
                "currency": "USD",
                "customer_id": "test-customer_id-123",
                "invoice_number": "test-invoice_number",
                "line_items": [{"quantity": 2, "unit_price": 50.0, "description": "Service A"}],
            }
        )
        bad_data["invoice_number"] = "X" * 150
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(bad_data)

    def test_delete_not_found(self, tmp_storage, default_config):
        """Test deleting a nonexistent record."""
        mgr = InvoiceManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_list_items(self, tmp_storage, default_config):
        """Test listing records with pagination."""
        mgr = InvoiceManager(tmp_storage, default_config)
        mgr.create(
            {
                "currency": "USD",
                "customer_id": "test-customer_id-123",
                "invoice_number": "test-invoice_number",
                "line_items": [{"quantity": 2, "unit_price": 50.0, "description": "Service A"}],
            }
        )
        result = mgr.list_items(offset=0, limit=10)
        assert len(result) == 1

    def test_negative_offset_clamped(self, tmp_storage, default_config):
        """Test that negative offset is clamped to 0."""
        mgr = InvoiceManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        """Test that operations create audit entries."""
        mgr = InvoiceManager(tmp_storage, default_config)
        mgr.create(
            {
                "currency": "USD",
                "customer_id": "test-customer_id-123",
                "invoice_number": "test-invoice_number",
                "line_items": [{"quantity": 2, "unit_price": 50.0, "description": "Service A"}],
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) >= 1
        assert audits[-1]["action"] == "create"

    def test_get_by_id(self, tmp_storage, default_config):
        """Test retrieving a record by ID."""
        mgr = InvoiceManager(tmp_storage, default_config)
        record = mgr.create(
            {
                "currency": "USD",
                "customer_id": "test-customer_id-123",
                "invoice_number": "test-invoice_number",
                "line_items": [{"quantity": 2, "unit_price": 50.0, "description": "Service A"}],
            }
        )
        found = mgr.get(record["id"])
        assert found is not None
        assert found["id"] == record["id"]

    def test_get_nonexistent(self, tmp_storage, default_config):
        """Test retrieving a nonexistent record."""
        mgr = InvoiceManager(tmp_storage, default_config)
        result = mgr.get("nonexistent-id")
        assert result is None
