import pytest

from fleet_ops.exceptions import ValidationError
from fleet_ops.roadside_assistance import RoadsideAssistanceManager


class TestRoadsideAssistance:
    def test_create(self, tmp_storage, default_config):
        mgr = RoadsideAssistanceManager(tmp_storage, default_config)
        result = mgr.create(
            {
                "driver_id": "test_driver_id",
                "incident_type": "test_incident_type",
                "location_lat": 40.7128,
                "location_lon": -74.0060,
                "vehicle_id": "test_vehicle_id",
            }
        )
        assert "id" in result
        assert "created_at" in result

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = RoadsideAssistanceManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"name": "x"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = RoadsideAssistanceManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "driver_id": "test_driver_id",
                "incident_type": "test_incident_type",
                "location_lat": 40.7128,
                "location_lon": -74.0060,
                "vehicle_id": "test_vehicle_id",
            }
        )
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = RoadsideAssistanceManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "driver_id": "test_driver_id",
                "incident_type": "test_incident_type",
                "location_lat": 40.7128,
                "location_lon": -74.0060,
                "vehicle_id": "test_vehicle_id",
            }
        )
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = RoadsideAssistanceManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(
                {
                    "driver_id": "test_driver_id",
                    "incident_type": "test_incident_type",
                    "location_lat": 40.7128,
                    "location_lon": -74.0060,
                    "vehicle_id": "XXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX",
                }
            )

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = RoadsideAssistanceManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_list_items(self, tmp_storage, default_config):
        mgr = RoadsideAssistanceManager(tmp_storage, default_config)
        mgr.create(
            {
                "driver_id": "test_driver_id",
                "incident_type": "test_incident_type",
                "location_lat": 40.7128,
                "location_lon": -74.0060,
                "vehicle_id": "test_vehicle_id",
            }
        )
        result = mgr.list_items()
        assert len(result) == 1

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = RoadsideAssistanceManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = RoadsideAssistanceManager(tmp_storage, default_config)
        mgr.create(
            {
                "driver_id": "test_driver_id",
                "incident_type": "test_incident_type",
                "location_lat": 40.7128,
                "location_lon": -74.0060,
                "vehicle_id": "test_vehicle_id",
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_get(self, tmp_storage, default_config):
        mgr = RoadsideAssistanceManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "driver_id": "test_driver_id",
                "incident_type": "test_incident_type",
                "location_lat": 40.7128,
                "location_lon": -74.0060,
                "vehicle_id": "test_vehicle_id",
            }
        )
        found = mgr.get(item["id"])
        assert found["id"] == item["id"]

    def test_get_not_found(self, tmp_storage, default_config):
        mgr = RoadsideAssistanceManager(tmp_storage, default_config)
        assert mgr.get("nonexistent") is None

    def test_access_denied(self, tmp_storage):
        mgr = RoadsideAssistanceManager(tmp_storage, {})
        from fleet_ops.exceptions import AuthenticationError

        with pytest.raises(AuthenticationError):
            mgr.list_unbound()
