import pytest

from fleet_ops.exceptions import (
    AuthenticationError,
    NotFoundError,
    ValidationError,
)
from fleet_ops.vehicle_inspection import VehicleInspectionManager


class TestVehicleInspection:
    def test_create(self, tmp_storage, default_config):
        mgr = VehicleInspectionManager(tmp_storage, default_config)
        i = mgr.create(
            {
                "vehicle_id": "v-001",
                "inspector": "John Smith",
                "inspection_date": "2025-03-01",
                "inspection_type": "annual",
            }
        )
        assert i["vehicle_id"] == "v-001"
        assert "id" in i
        assert "created_at" in i

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = VehicleInspectionManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"vehicle_id": "X"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = VehicleInspectionManager(tmp_storage, default_config)
        i = mgr.create(
            {
                "vehicle_id": "v-001",
                "inspector": "John Smith",
                "inspection_date": "2025-03-01",
                "inspection_type": "annual",
            }
        )
        with pytest.raises(ValueError, match="protected"):
            mgr.update(i["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = VehicleInspectionManager(tmp_storage, default_config)
        i = mgr.create(
            {
                "vehicle_id": "v-001",
                "inspector": "John Smith",
                "inspection_date": "2025-03-01",
                "inspection_type": "annual",
            }
        )
        with pytest.raises(ValueError, match="Unknown"):
            mgr.update(i["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = VehicleInspectionManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(
                {
                    "vehicle_id": "v-001",
                    "inspector": "X" * 250,
                    "inspection_date": "2025-03-01",
                    "inspection_type": "annual",
                }
            )

    def test_record_result(self, tmp_storage, default_config):
        mgr = VehicleInspectionManager(tmp_storage, default_config)
        i = mgr.create(
            {
                "vehicle_id": "v-001",
                "inspector": "John Smith",
                "inspection_date": "2025-03-01",
                "inspection_type": "annual",
            }
        )
        result = mgr.record_result(i["id"], "pass")
        assert result["result"] == "pass"

    def test_record_result_not_found(self, tmp_storage, default_config):
        mgr = VehicleInspectionManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.record_result("fake-id", "pass")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = VehicleInspectionManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = VehicleInspectionManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = VehicleInspectionManager(tmp_storage, default_config)
        mgr.create(
            {
                "vehicle_id": "v-001",
                "inspector": "John Smith",
                "inspection_date": "2025-03-01",
                "inspection_type": "annual",
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_get(self, tmp_storage, default_config):
        mgr = VehicleInspectionManager(tmp_storage, default_config)
        i = mgr.create(
            {
                "vehicle_id": "v-001",
                "inspector": "John Smith",
                "inspection_date": "2025-03-01",
                "inspection_type": "annual",
            }
        )
        found = mgr.get(i["id"])
        assert found is not None
        assert found["id"] == i["id"]

    def test_get_not_found(self, tmp_storage, default_config):
        mgr = VehicleInspectionManager(tmp_storage, default_config)
        assert mgr.get("nonexistent") is None

    def test_delete(self, tmp_storage, default_config):
        mgr = VehicleInspectionManager(tmp_storage, default_config)
        i = mgr.create(
            {
                "vehicle_id": "v-001",
                "inspector": "John Smith",
                "inspection_date": "2025-03-01",
                "inspection_type": "annual",
            }
        )
        assert mgr.delete(i["id"]) is True
        assert mgr.get(i["id"]) is None

    def test_access_denied(self, tmp_storage):
        mgr = VehicleInspectionManager(tmp_storage, {})
        with pytest.raises(AuthenticationError):
            mgr.list_items()

    def test_list_items(self, tmp_storage, default_config):
        mgr = VehicleInspectionManager(tmp_storage, default_config)
        mgr.create(
            {
                "vehicle_id": "v-001",
                "inspector": "John Smith",
                "inspection_date": "2025-03-01",
                "inspection_type": "annual",
            }
        )
        items = mgr.list_items()
        assert len(items) == 1
