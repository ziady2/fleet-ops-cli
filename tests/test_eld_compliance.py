"""Tests for eld_compliance module."""

import pytest

from fleet_ops.eld_compliance import EldComplianceManager
from fleet_ops.exceptions import ValidationError


class TestEldComplianceManager:
    """Test suite for EldComplianceManager."""

    def test_create_record(self, tmp_storage, default_config):
        """Test creating a new record."""
        mgr = EldComplianceManager(tmp_storage, default_config)
        record = mgr.create(
            {
                "driver_id": "test-driver_id-123",
                "duty_status": "driving",
                "end_time": "2024-06-15T10:00:00Z",
                "record_date": "2024-06-15T10:00:00Z",
                "start_time": "2024-06-15T10:00:00Z",
            }
        )
        assert "id" in record
        assert "created_at" in record

    def test_create_missing_fields(self, tmp_storage, default_config):
        """Test creating with missing required fields."""
        mgr = EldComplianceManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({})

    def test_update_protected_fields(self, tmp_storage, default_config):
        """Test that protected fields cannot be updated."""
        mgr = EldComplianceManager(tmp_storage, default_config)
        record = mgr.create(
            {
                "driver_id": "test-driver_id-123",
                "duty_status": "driving",
                "end_time": "2024-06-15T10:00:00Z",
                "record_date": "2024-06-15T10:00:00Z",
                "start_time": "2024-06-15T10:00:00Z",
            }
        )
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(record["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        """Test that unknown fields are rejected."""
        mgr = EldComplianceManager(tmp_storage, default_config)
        record = mgr.create(
            {
                "driver_id": "test-driver_id-123",
                "duty_status": "driving",
                "end_time": "2024-06-15T10:00:00Z",
                "record_date": "2024-06-15T10:00:00Z",
                "start_time": "2024-06-15T10:00:00Z",
            }
        )
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(record["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        """Test that string length limits are enforced."""
        mgr = EldComplianceManager(tmp_storage, default_config)
        bad_data = dict(
            {
                "driver_id": "test-driver_id-123",
                "duty_status": "driving",
                "end_time": "2024-06-15T10:00:00Z",
                "record_date": "2024-06-15T10:00:00Z",
                "start_time": "2024-06-15T10:00:00Z",
            }
        )
        bad_data["location"] = "X" * 600
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(bad_data)

    def test_delete_not_found(self, tmp_storage, default_config):
        """Test deleting a nonexistent record."""
        mgr = EldComplianceManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_list_items(self, tmp_storage, default_config):
        """Test listing records with pagination."""
        mgr = EldComplianceManager(tmp_storage, default_config)
        mgr.create(
            {
                "driver_id": "test-driver_id-123",
                "duty_status": "driving",
                "end_time": "2024-06-15T10:00:00Z",
                "record_date": "2024-06-15T10:00:00Z",
                "start_time": "2024-06-15T10:00:00Z",
            }
        )
        result = mgr.list_items(offset=0, limit=10)
        assert len(result) == 1

    def test_negative_offset_clamped(self, tmp_storage, default_config):
        """Test that negative offset is clamped to 0."""
        mgr = EldComplianceManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        """Test that operations create audit entries."""
        mgr = EldComplianceManager(tmp_storage, default_config)
        mgr.create(
            {
                "driver_id": "test-driver_id-123",
                "duty_status": "driving",
                "end_time": "2024-06-15T10:00:00Z",
                "record_date": "2024-06-15T10:00:00Z",
                "start_time": "2024-06-15T10:00:00Z",
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) >= 1
        assert audits[-1]["action"] == "create"

    def test_get_by_id(self, tmp_storage, default_config):
        """Test retrieving a record by ID."""
        mgr = EldComplianceManager(tmp_storage, default_config)
        record = mgr.create(
            {
                "driver_id": "test-driver_id-123",
                "duty_status": "driving",
                "end_time": "2024-06-15T10:00:00Z",
                "record_date": "2024-06-15T10:00:00Z",
                "start_time": "2024-06-15T10:00:00Z",
            }
        )
        found = mgr.get(record["id"])
        assert found is not None
        assert found["id"] == record["id"]

    def test_get_nonexistent(self, tmp_storage, default_config):
        """Test retrieving a nonexistent record."""
        mgr = EldComplianceManager(tmp_storage, default_config)
        result = mgr.get("nonexistent-id")
        assert result is None
