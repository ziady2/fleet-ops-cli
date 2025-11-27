import pytest

from fleet_ops.driver_wellness import DriverWellnessManager
from fleet_ops.exceptions import ValidationError


class TestDriverWellness:
    def test_create(self, tmp_storage, default_config):
        mgr = DriverWellnessManager(tmp_storage, default_config)
        result = mgr.create(
            {
                "assessment_type": "test_assessment_type",
                "driver_id": "test_driver_id",
            }
        )
        assert "id" in result
        assert "created_at" in result

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = DriverWellnessManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"name": "x"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = DriverWellnessManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "assessment_type": "test_assessment_type",
                "driver_id": "test_driver_id",
            }
        )
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = DriverWellnessManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "assessment_type": "test_assessment_type",
                "driver_id": "test_driver_id",
            }
        )
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = DriverWellnessManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(
                {
                    "assessment_type": "test_assessment_type",
                    "driver_id": "XXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX",
                }
            )

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = DriverWellnessManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_list_items(self, tmp_storage, default_config):
        mgr = DriverWellnessManager(tmp_storage, default_config)
        mgr.create(
            {
                "assessment_type": "test_assessment_type",
                "driver_id": "test_driver_id",
            }
        )
        result = mgr.list_items()
        assert len(result) == 1

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = DriverWellnessManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = DriverWellnessManager(tmp_storage, default_config)
        mgr.create(
            {
                "assessment_type": "test_assessment_type",
                "driver_id": "test_driver_id",
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_get(self, tmp_storage, default_config):
        mgr = DriverWellnessManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "assessment_type": "test_assessment_type",
                "driver_id": "test_driver_id",
            }
        )
        found = mgr.get(item["id"])
        assert found["id"] == item["id"]

    def test_get_not_found(self, tmp_storage, default_config):
        mgr = DriverWellnessManager(tmp_storage, default_config)
        assert mgr.get("nonexistent") is None

    def test_access_denied(self, tmp_storage):
        mgr = DriverWellnessManager(tmp_storage, {})
        from fleet_ops.exceptions import AuthenticationError

        with pytest.raises(AuthenticationError):
            mgr.list_unbound()
