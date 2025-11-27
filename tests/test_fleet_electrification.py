"""Tests for fleet_electrification module."""

import pytest

from fleet_ops.fleet_electrification import FleetElectrificationManager
from fleet_ops.exceptions import NotFoundError, ValidationError


class TestFleetElectrificationManager:
    def test_create(self, tmp_storage, default_config):
        mgr = FleetElectrificationManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "vehicle_id": "v-01",
                "vehicle_type": "sedan",
                "powertrain_type": "bev",
            }
        )
        assert "id" in item
        assert "created_at" in item

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = FleetElectrificationManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = FleetElectrificationManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "vehicle_id": "v-01",
                "vehicle_type": "sedan",
                "powertrain_type": "bev",
            }
        )
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = FleetElectrificationManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "vehicle_id": "v-01",
                "vehicle_type": "sedan",
                "powertrain_type": "bev",
            }
        )
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = FleetElectrificationManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(
                {
                    "vehicle_id": "X" * 200,
                    "vehicle_type": "sedan",
                    "powertrain_type": "bev",
                }
            )

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = FleetElectrificationManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_pagination(self, tmp_storage, default_config):
        mgr = FleetElectrificationManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = FleetElectrificationManager(tmp_storage, default_config)
        mgr.create(
            {
                "vehicle_id": "v-01",
                "vehicle_type": "sedan",
                "powertrain_type": "bev",
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_set_range_not_found(self, tmp_storage, default_config):
        mgr = FleetElectrificationManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.set_range("fake-id", 300.0)
