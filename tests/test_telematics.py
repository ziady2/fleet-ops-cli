import pytest

from fleet_ops.exceptions import AuthenticationError, ValidationError
from fleet_ops.telematics import TelematicsManager


class TestTelematics:
    def test_create(self, tmp_storage, default_config):
        mgr = TelematicsManager(tmp_storage, default_config)
        t = mgr.create(
            {
                "vehicle_id": "v-001",
                "device_id": "DEV-001",
                "timestamp": "2025-01-01T12:00:00Z",
                "data_type": "location",
            }
        )
        assert t["vehicle_id"] == "v-001"
        assert "id" in t
        assert "created_at" in t

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = TelematicsManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"vehicle_id": "X"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = TelematicsManager(tmp_storage, default_config)
        t = mgr.create(
            {
                "vehicle_id": "v-001",
                "device_id": "DEV-001",
                "timestamp": "2025-01-01T12:00:00Z",
                "data_type": "location",
            }
        )
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(t["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = TelematicsManager(tmp_storage, default_config)
        t = mgr.create(
            {
                "vehicle_id": "v-001",
                "device_id": "DEV-001",
                "timestamp": "2025-01-01T12:00:00Z",
                "data_type": "location",
            }
        )
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(t["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = TelematicsManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(
                {
                    "vehicle_id": "v-001",
                    "device_id": "X" * 150,
                    "timestamp": "2025-01-01T12:00:00Z",
                    "data_type": "location",
                }
            )

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = TelematicsManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = TelematicsManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = TelematicsManager(tmp_storage, default_config)
        mgr.create(
            {
                "vehicle_id": "v-001",
                "device_id": "DEV-001",
                "timestamp": "2025-01-01T12:00:00Z",
                "data_type": "location",
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_get(self, tmp_storage, default_config):
        mgr = TelematicsManager(tmp_storage, default_config)
        t = mgr.create(
            {
                "vehicle_id": "v-001",
                "device_id": "DEV-001",
                "timestamp": "2025-01-01T12:00:00Z",
                "data_type": "location",
            }
        )
        found = mgr.get(t["id"])
        assert found is not None
        assert found["id"] == t["id"]

    def test_get_not_found(self, tmp_storage, default_config):
        mgr = TelematicsManager(tmp_storage, default_config)
        assert mgr.get("nonexistent") is None

    def test_delete(self, tmp_storage, default_config):
        mgr = TelematicsManager(tmp_storage, default_config)
        t = mgr.create(
            {
                "vehicle_id": "v-001",
                "device_id": "DEV-001",
                "timestamp": "2025-01-01T12:00:00Z",
                "data_type": "location",
            }
        )
        assert mgr.delete(t["id"]) is True
        assert mgr.get(t["id"]) is None

    def test_access_denied(self, tmp_storage):
        mgr = TelematicsManager(tmp_storage, {})
        with pytest.raises(AuthenticationError):
            mgr.list_items()

    def test_list_items(self, tmp_storage, default_config):
        mgr = TelematicsManager(tmp_storage, default_config)
        mgr.create(
            {
                "vehicle_id": "v-001",
                "device_id": "DEV-001",
                "timestamp": "2025-01-01T12:00:00Z",
                "data_type": "location",
            }
        )
        items = mgr.list_items()
        assert len(items) == 1
