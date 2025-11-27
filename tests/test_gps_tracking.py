import pytest

from fleet_ops.exceptions import AuthenticationError, ValidationError
from fleet_ops.gps_tracking import GpsTrackingManager


class TestGpsTracking:
    def test_create(self, tmp_storage, default_config):
        mgr = GpsTrackingManager(tmp_storage, default_config)
        g = mgr.create(
            {
                "vehicle_id": "v-001",
                "latitude": 40.7128,
                "longitude": -74.006,
                "timestamp": "2025-01-01T12:00:00Z",
            }
        )
        assert g["vehicle_id"] == "v-001"
        assert "id" in g
        assert "created_at" in g

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = GpsTrackingManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"vehicle_id": "X"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = GpsTrackingManager(tmp_storage, default_config)
        g = mgr.create(
            {
                "vehicle_id": "v-001",
                "latitude": 40.7128,
                "longitude": -74.006,
                "timestamp": "2025-01-01T12:00:00Z",
            }
        )
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(g["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = GpsTrackingManager(tmp_storage, default_config)
        g = mgr.create(
            {
                "vehicle_id": "v-001",
                "latitude": 40.7128,
                "longitude": -74.006,
                "timestamp": "2025-01-01T12:00:00Z",
            }
        )
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(g["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = GpsTrackingManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(
                {
                    "vehicle_id": "v-001",
                    "latitude": 40.7128,
                    "longitude": -74.006,
                    "timestamp": "2025-01-01T12:00:00Z",
                    "event_type": "X" * 100,
                }
            )

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = GpsTrackingManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = GpsTrackingManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = GpsTrackingManager(tmp_storage, default_config)
        mgr.create(
            {
                "vehicle_id": "v-001",
                "latitude": 40.7128,
                "longitude": -74.006,
                "timestamp": "2025-01-01T12:00:00Z",
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_get(self, tmp_storage, default_config):
        mgr = GpsTrackingManager(tmp_storage, default_config)
        g = mgr.create(
            {
                "vehicle_id": "v-001",
                "latitude": 40.7128,
                "longitude": -74.006,
                "timestamp": "2025-01-01T12:00:00Z",
            }
        )
        found = mgr.get(g["id"])
        assert found is not None
        assert found["id"] == g["id"]

    def test_get_not_found(self, tmp_storage, default_config):
        mgr = GpsTrackingManager(tmp_storage, default_config)
        assert mgr.get("nonexistent") is None

    def test_delete(self, tmp_storage, default_config):
        mgr = GpsTrackingManager(tmp_storage, default_config)
        g = mgr.create(
            {
                "vehicle_id": "v-001",
                "latitude": 40.7128,
                "longitude": -74.006,
                "timestamp": "2025-01-01T12:00:00Z",
            }
        )
        assert mgr.delete(g["id"]) is True
        assert mgr.get(g["id"]) is None

    def test_access_denied(self, tmp_storage):
        mgr = GpsTrackingManager(tmp_storage, {})
        with pytest.raises(AuthenticationError):
            mgr.list_items()

    def test_list_items(self, tmp_storage, default_config):
        mgr = GpsTrackingManager(tmp_storage, default_config)
        mgr.create(
            {
                "vehicle_id": "v-001",
                "latitude": 40.7128,
                "longitude": -74.006,
                "timestamp": "2025-01-01T12:00:00Z",
            }
        )
        items = mgr.list_items()
        assert len(items) == 1
