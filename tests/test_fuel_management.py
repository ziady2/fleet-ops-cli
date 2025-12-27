import pytest

from fleet_ops.exceptions import (
    AuthenticationError,
    NotFoundError,
    ValidationError,
)
from fleet_ops.fuel_management import FuelManagementManager


class TestFuelManagement:
    def test_create(self, tmp_storage, default_config):
        mgr = FuelManagementManager(tmp_storage, default_config)
        r = mgr.create(
            {
                "vehicle_id": "v-001",
                "fuel_type": "diesel",
                "quantity_liters": 80,
                "cost": 120.5,
            }
        )
        assert r["vehicle_id"] == "v-001"
        assert "id" in r
        assert "created_at" in r

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = FuelManagementManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"vehicle_id": "X"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = FuelManagementManager(tmp_storage, default_config)
        r = mgr.create(
            {
                "vehicle_id": "v-001",
                "fuel_type": "diesel",
                "quantity_liters": 80,
                "cost": 120.5,
            }
        )
        with pytest.raises(ValueError, match="protected"):
            mgr.update(r["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = FuelManagementManager(tmp_storage, default_config)
        r = mgr.create(
            {
                "vehicle_id": "v-001",
                "fuel_type": "diesel",
                "quantity_liters": 80,
                "cost": 120.5,
            }
        )
        with pytest.raises(ValueError, match="Unknown"):
            mgr.update(r["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = FuelManagementManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(
                {
                    "vehicle_id": "v-001",
                    "fuel_type": "diesel",
                    "quantity_liters": 80,
                    "cost": 120.5,
                    "station": "X" * 250,
                }
            )

    def test_add_receipt(self, tmp_storage, default_config):
        mgr = FuelManagementManager(tmp_storage, default_config)
        r = mgr.create(
            {
                "vehicle_id": "v-001",
                "fuel_type": "diesel",
                "quantity_liters": 80,
                "cost": 120.5,
            }
        )
        result = mgr.add_receipt(r["id"], "RCP-001")
        assert result["receipt_number"] == "RCP-001"

    def test_add_receipt_not_found(self, tmp_storage, default_config):
        mgr = FuelManagementManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.add_receipt("fake-id", "RCP-001")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = FuelManagementManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = FuelManagementManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = FuelManagementManager(tmp_storage, default_config)
        mgr.create(
            {
                "vehicle_id": "v-001",
                "fuel_type": "diesel",
                "quantity_liters": 80,
                "cost": 120.5,
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_get(self, tmp_storage, default_config):
        mgr = FuelManagementManager(tmp_storage, default_config)
        r = mgr.create(
            {
                "vehicle_id": "v-001",
                "fuel_type": "diesel",
                "quantity_liters": 80,
                "cost": 120.5,
            }
        )
        found = mgr.get(r["id"])
        assert found is not None
        assert found["id"] == r["id"]

    def test_get_not_found(self, tmp_storage, default_config):
        mgr = FuelManagementManager(tmp_storage, default_config)
        assert mgr.get("nonexistent") is None

    def test_delete(self, tmp_storage, default_config):
        mgr = FuelManagementManager(tmp_storage, default_config)
        r = mgr.create(
            {
                "vehicle_id": "v-001",
                "fuel_type": "diesel",
                "quantity_liters": 80,
                "cost": 120.5,
            }
        )
        assert mgr.delete(r["id"]) is True
        assert mgr.get(r["id"]) is None

    def test_access_denied(self, tmp_storage):
        mgr = FuelManagementManager(tmp_storage, {})
        with pytest.raises(AuthenticationError):
            mgr.list_items()

    def test_list_items(self, tmp_storage, default_config):
        mgr = FuelManagementManager(tmp_storage, default_config)
        mgr.create(
            {
                "vehicle_id": "v-001",
                "fuel_type": "diesel",
                "quantity_liters": 80,
                "cost": 120.5,
            }
        )
        items = mgr.list_items()
        assert len(items) == 1
