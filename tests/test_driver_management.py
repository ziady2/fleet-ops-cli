import pytest

from fleet_ops.driver_management import DriverManagementManager
from fleet_ops.exceptions import (
    AuthenticationError,
    NotFoundError,
    ValidationError,
)


class TestDriverManagement:
    def test_create(self, tmp_storage, default_config):
        mgr = DriverManagementManager(tmp_storage, default_config)
        d = mgr.create(
            {
                "name": "John Doe",
                "license_number": "DL-12345",
                "license_type": "CDL-A",
                "phone": "555-0100",
            }
        )
        assert d["name"] == "John Doe"
        assert "id" in d
        assert "created_at" in d

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = DriverManagementManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"name": "X"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = DriverManagementManager(tmp_storage, default_config)
        d = mgr.create(
            {
                "name": "John Doe",
                "license_number": "DL-12345",
                "license_type": "CDL-A",
                "phone": "555-0100",
            }
        )
        with pytest.raises(ValueError, match="protected"):
            mgr.update(d["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = DriverManagementManager(tmp_storage, default_config)
        d = mgr.create(
            {
                "name": "John Doe",
                "license_number": "DL-12345",
                "license_type": "CDL-A",
                "phone": "555-0100",
            }
        )
        with pytest.raises(ValueError, match="Unknown"):
            mgr.update(d["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = DriverManagementManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(
                {
                    "name": "X" * 250,
                    "license_number": "DL-12345",
                    "license_type": "CDL-A",
                    "phone": "555-0100",
                }
            )

    def test_assign_vehicle(self, tmp_storage, default_config):
        mgr = DriverManagementManager(tmp_storage, default_config)
        d = mgr.create(
            {
                "name": "John Doe",
                "license_number": "DL-12345",
                "license_type": "CDL-A",
                "phone": "555-0100",
            }
        )
        result = mgr.assign_vehicle(d["id"], "vehicle-abc")
        assert result["assigned_vehicle"] == "vehicle-abc"

    def test_assign_vehicle_not_found(self, tmp_storage, default_config):
        mgr = DriverManagementManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.assign_vehicle("fake-id", "vehicle-abc")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = DriverManagementManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = DriverManagementManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = DriverManagementManager(tmp_storage, default_config)
        mgr.create(
            {
                "name": "John Doe",
                "license_number": "DL-12345",
                "license_type": "CDL-A",
                "phone": "555-0100",
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_get(self, tmp_storage, default_config):
        mgr = DriverManagementManager(tmp_storage, default_config)
        d = mgr.create(
            {
                "name": "John Doe",
                "license_number": "DL-12345",
                "license_type": "CDL-A",
                "phone": "555-0100",
            }
        )
        found = mgr.get(d["id"])
        assert found is not None
        assert found["id"] == d["id"]

    def test_get_not_found(self, tmp_storage, default_config):
        mgr = DriverManagementManager(tmp_storage, default_config)
        assert mgr.get("nonexistent") is None

    def test_delete(self, tmp_storage, default_config):
        mgr = DriverManagementManager(tmp_storage, default_config)
        d = mgr.create(
            {
                "name": "John Doe",
                "license_number": "DL-12345",
                "license_type": "CDL-A",
                "phone": "555-0100",
            }
        )
        assert mgr.delete(d["id"]) is True
        assert mgr.get(d["id"]) is None

    def test_access_denied(self, tmp_storage):
        mgr = DriverManagementManager(tmp_storage, {})
        with pytest.raises(AuthenticationError):
            mgr.list_items()

    def test_list_items(self, tmp_storage, default_config):
        mgr = DriverManagementManager(tmp_storage, default_config)
        mgr.create(
            {
                "name": "John Doe",
                "license_number": "DL-12345",
                "license_type": "CDL-A",
                "phone": "555-0100",
            }
        )
        items = mgr.list_items()
        assert len(items) == 1
