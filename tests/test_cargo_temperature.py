"""Tests for cargo_temperature module."""

import pytest

from fleet_ops.cargo_temperature import CargoTemperatureManager
from fleet_ops.exceptions import NotFoundError, ValidationError


class TestCargoTemperatureManager:
    def test_create(self, tmp_storage, default_config):
        mgr = CargoTemperatureManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "shipment_id": "ship-01",
                "cargo_type": "frozen",
                "sensor_id": "sens-01",
            }
        )
        assert "id" in item
        assert "created_at" in item

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = CargoTemperatureManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = CargoTemperatureManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "shipment_id": "ship-01",
                "cargo_type": "frozen",
                "sensor_id": "sens-01",
            }
        )
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = CargoTemperatureManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "shipment_id": "ship-01",
                "cargo_type": "frozen",
                "sensor_id": "sens-01",
            }
        )
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = CargoTemperatureManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(
                {
                    "shipment_id": "X" * 200,
                    "cargo_type": "frozen",
                    "sensor_id": "sens-01",
                }
            )

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = CargoTemperatureManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_pagination(self, tmp_storage, default_config):
        mgr = CargoTemperatureManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = CargoTemperatureManager(tmp_storage, default_config)
        mgr.create(
            {
                "shipment_id": "ship-01",
                "cargo_type": "frozen",
                "sensor_id": "sens-01",
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_trigger_alert_not_found(self, tmp_storage, default_config):
        mgr = CargoTemperatureManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.trigger_alert("fake-id", "temp breach")
