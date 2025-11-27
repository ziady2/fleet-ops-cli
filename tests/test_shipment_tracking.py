"""Tests for shipment_tracking module."""

import pytest

from fleet_ops.exceptions import ValidationError
from fleet_ops.shipment_tracking import ShipmentTrackingManager


class TestShipmentTrackingManager:
    """Test suite for ShipmentTrackingManager."""

    def test_create_record(self, tmp_storage, default_config):
        """Test creating a new record."""
        mgr = ShipmentTrackingManager(tmp_storage, default_config)
        record = mgr.create(
            {
                "destination": "test-destination",
                "origin": "test-origin",
                "shipment_number": "test-shipment_number",
                "shipper_id": "test-shipper_id-123",
            }
        )
        assert "id" in record
        assert "created_at" in record

    def test_create_missing_fields(self, tmp_storage, default_config):
        """Test creating with missing required fields."""
        mgr = ShipmentTrackingManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({})

    def test_update_protected_fields(self, tmp_storage, default_config):
        """Test that protected fields cannot be updated."""
        mgr = ShipmentTrackingManager(tmp_storage, default_config)
        record = mgr.create(
            {
                "destination": "test-destination",
                "origin": "test-origin",
                "shipment_number": "test-shipment_number",
                "shipper_id": "test-shipper_id-123",
            }
        )
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(record["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        """Test that unknown fields are rejected."""
        mgr = ShipmentTrackingManager(tmp_storage, default_config)
        record = mgr.create(
            {
                "destination": "test-destination",
                "origin": "test-origin",
                "shipment_number": "test-shipment_number",
                "shipper_id": "test-shipper_id-123",
            }
        )
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(record["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        """Test that string length limits are enforced."""
        mgr = ShipmentTrackingManager(tmp_storage, default_config)
        bad_data = dict(
            {
                "destination": "test-destination",
                "origin": "test-origin",
                "shipment_number": "test-shipment_number",
                "shipper_id": "test-shipper_id-123",
            }
        )
        bad_data["shipment_number"] = "X" * 150
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(bad_data)

    def test_delete_not_found(self, tmp_storage, default_config):
        """Test deleting a nonexistent record."""
        mgr = ShipmentTrackingManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_list_items(self, tmp_storage, default_config):
        """Test listing records with pagination."""
        mgr = ShipmentTrackingManager(tmp_storage, default_config)
        mgr.create(
            {
                "destination": "test-destination",
                "origin": "test-origin",
                "shipment_number": "test-shipment_number",
                "shipper_id": "test-shipper_id-123",
            }
        )
        result = mgr.list_items(offset=0, limit=10)
        assert len(result) == 1

    def test_negative_offset_clamped(self, tmp_storage, default_config):
        """Test that negative offset is clamped to 0."""
        mgr = ShipmentTrackingManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        """Test that operations create audit entries."""
        mgr = ShipmentTrackingManager(tmp_storage, default_config)
        mgr.create(
            {
                "destination": "test-destination",
                "origin": "test-origin",
                "shipment_number": "test-shipment_number",
                "shipper_id": "test-shipper_id-123",
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) >= 1
        assert audits[-1]["action"] == "create"

    def test_get_by_id(self, tmp_storage, default_config):
        """Test retrieving a record by ID."""
        mgr = ShipmentTrackingManager(tmp_storage, default_config)
        record = mgr.create(
            {
                "destination": "test-destination",
                "origin": "test-origin",
                "shipment_number": "test-shipment_number",
                "shipper_id": "test-shipper_id-123",
            }
        )
        found = mgr.get(record["id"])
        assert found is not None
        assert found["id"] == record["id"]

    def test_get_nonexistent(self, tmp_storage, default_config):
        """Test retrieving a nonexistent record."""
        mgr = ShipmentTrackingManager(tmp_storage, default_config)
        result = mgr.get("nonexistent-id")
        assert result is None
