import pytest

from fleet_ops.cargo_management import CargoManagementManager
from fleet_ops.exceptions import (
    AuthenticationError,
    NotFoundError,
    ValidationError,
)


class TestCargoManagement:
    def test_create(self, tmp_storage, default_config):
        mgr = CargoManagementManager(tmp_storage, default_config)
        c = mgr.create(
            {
                "cargo_id_code": "CRG-001",
                "description": "Electronics",
                "weight_kg": 500,
                "classification": "general",
            }
        )
        assert c["cargo_id_code"] == "CRG-001"
        assert "id" in c
        assert "created_at" in c

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = CargoManagementManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"cargo_id_code": "X"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = CargoManagementManager(tmp_storage, default_config)
        c = mgr.create(
            {
                "cargo_id_code": "CRG-001",
                "description": "Electronics",
                "weight_kg": 500,
                "classification": "general",
            }
        )
        with pytest.raises(ValueError, match="protected"):
            mgr.update(c["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = CargoManagementManager(tmp_storage, default_config)
        c = mgr.create(
            {
                "cargo_id_code": "CRG-001",
                "description": "Electronics",
                "weight_kg": 500,
                "classification": "general",
            }
        )
        with pytest.raises(ValueError, match="Unknown"):
            mgr.update(c["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = CargoManagementManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(
                {
                    "cargo_id_code": "CRG-001",
                    "description": "X" * 550,
                    "weight_kg": 500,
                    "classification": "general",
                }
            )

    def test_classify_cargo(self, tmp_storage, default_config):
        mgr = CargoManagementManager(tmp_storage, default_config)
        c = mgr.create(
            {
                "cargo_id_code": "CRG-001",
                "description": "Electronics",
                "weight_kg": 500,
                "classification": "general",
            }
        )
        result = mgr.classify_cargo(c["id"], "hazardous")
        assert result["classification"] == "hazardous"

    def test_classify_cargo_not_found(self, tmp_storage, default_config):
        mgr = CargoManagementManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.classify_cargo("fake-id", "hazardous")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = CargoManagementManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = CargoManagementManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = CargoManagementManager(tmp_storage, default_config)
        mgr.create(
            {
                "cargo_id_code": "CRG-001",
                "description": "Electronics",
                "weight_kg": 500,
                "classification": "general",
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_get(self, tmp_storage, default_config):
        mgr = CargoManagementManager(tmp_storage, default_config)
        c = mgr.create(
            {
                "cargo_id_code": "CRG-001",
                "description": "Electronics",
                "weight_kg": 500,
                "classification": "general",
            }
        )
        found = mgr.get(c["id"])
        assert found is not None
        assert found["id"] == c["id"]

    def test_get_not_found(self, tmp_storage, default_config):
        mgr = CargoManagementManager(tmp_storage, default_config)
        assert mgr.get("nonexistent") is None

    def test_delete(self, tmp_storage, default_config):
        mgr = CargoManagementManager(tmp_storage, default_config)
        c = mgr.create(
            {
                "cargo_id_code": "CRG-001",
                "description": "Electronics",
                "weight_kg": 500,
                "classification": "general",
            }
        )
        assert mgr.delete(c["id"]) is True
        assert mgr.get(c["id"]) is None

    def test_access_denied(self, tmp_storage):
        mgr = CargoManagementManager(tmp_storage, {})
        with pytest.raises(AuthenticationError):
            mgr.list_items()

    def test_list_items(self, tmp_storage, default_config):
        mgr = CargoManagementManager(tmp_storage, default_config)
        mgr.create(
            {
                "cargo_id_code": "CRG-001",
                "description": "Electronics",
                "weight_kg": 500,
                "classification": "general",
            }
        )
        items = mgr.list_items()
        assert len(items) == 1
