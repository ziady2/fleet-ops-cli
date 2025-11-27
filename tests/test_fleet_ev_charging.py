"""Tests for fleet EV charging."""

import pytest

from fleet_ops.fleet_ev_charging import FleetEvChargingManager
from fleet_ops.exceptions import NotFoundError, ValidationError


class TestFleetEvCharging:
    def test_create(self, tmp_storage, default_config):
        mgr = FleetEvChargingManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "station_id": "CS-001",
                "location": "HQ Parking Lot",
                "connector_type": "CCS",
            }
        )
        assert item["station_id"] == "CS-001"
        assert "id" in item

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = FleetEvChargingManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"station_id": "CS-001"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = FleetEvChargingManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "station_id": "CS-001",
                "location": "HQ Parking Lot",
                "connector_type": "CCS",
            }
        )
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = FleetEvChargingManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "station_id": "CS-001",
                "location": "HQ Parking Lot",
                "connector_type": "CCS",
            }
        )
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = FleetEvChargingManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(
                {
                    "station_id": "C" * 200,
                    "location": "HQ Parking Lot",
                    "connector_type": "CCS",
                }
            )

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = FleetEvChargingManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = FleetEvChargingManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = FleetEvChargingManager(tmp_storage, default_config)
        mgr.create(
            {
                "station_id": "CS-001",
                "location": "HQ Parking Lot",
                "connector_type": "CCS",
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_set_operational_status_not_found(self, tmp_storage, default_config):
        mgr = FleetEvChargingManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.set_operational_status("fake-id", "offline")
