"""Tests for DriverLicensingManager."""

import pytest

from fleet_ops.driver_licensing import DriverLicensingManager
from fleet_ops.exceptions import NotFoundError, ValidationError


class TestDriverLicensingManager:
    def test_create(self, tmp_storage, default_config):
        mgr = DriverLicensingManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "driver_id": "test-driver_id",
                "license_class": "test-license_class",
                "license_number": "test-license_number",
                "state": "test-state",
            }
        )
        assert "id" in item
        assert "created_at" in item

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = DriverLicensingManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"driver_id": "x"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = DriverLicensingManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "driver_id": "test-driver_id",
                "license_class": "test-license_class",
                "license_number": "test-license_number",
                "state": "test-state",
            }
        )
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = DriverLicensingManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "driver_id": "test-driver_id",
                "license_class": "test-license_class",
                "license_number": "test-license_number",
                "state": "test-state",
            }
        )
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = DriverLicensingManager(tmp_storage, default_config)
        data = {
            "driver_id": "test-driver_id",
            "license_class": "test-license_class",
            "license_number": "test-license_number",
            "state": "test-state",
        }
        data["license_number"] = "X" * 60
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(data)

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = DriverLicensingManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = DriverLicensingManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = DriverLicensingManager(tmp_storage, default_config)
        mgr.create(
            {
                "driver_id": "test-driver_id",
                "license_class": "test-license_class",
                "license_number": "test-license_number",
                "state": "test-state",
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) >= 1
        assert audits[0]["action"] == "create"

    def test_access_denied(self, tmp_storage):
        mgr = DriverLicensingManager(tmp_storage, {})
        from fleet_ops.exceptions import AuthenticationError

        with pytest.raises(AuthenticationError):
            mgr.create(
                {
                    "driver_id": "test-driver_id",
                    "license_class": "test-license_class",
                    "license_number": "test-license_number",
                    "state": "test-state",
                }
            )

    def test_check_expiring_licenses(self, tmp_storage, default_config):
        mgr = DriverLicensingManager(tmp_storage, default_config)
        mgr.create(
            {
                "driver_id": "test-driver_id",
                "license_class": "test-license_class",
                "license_number": "test-license_number",
                "state": "test-state",
            }
        )
        result = mgr.check_expiring_licenses(days_ahead=30)
        assert result is not None

    def test_renew_license_not_found(self, tmp_storage, default_config):
        mgr = DriverLicensingManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.renew_license("fake-id", "2025-12-31")
