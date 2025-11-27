"""Tests for EquipmentCalibrationManager."""

import pytest

from fleet_ops.equipment_calibration import EquipmentCalibrationManager
from fleet_ops.exceptions import NotFoundError, ValidationError


class TestEquipmentCalibrationManager:
    def test_create(self, tmp_storage, default_config):
        mgr = EquipmentCalibrationManager(tmp_storage, default_config)
        item = mgr.create(
            {"calibration_type": "t-calibrat", "equipment_id": "t-equipmen", "equipment_type": "t-equipmen"}
        )
        assert "id" in item
        assert "created_at" in item

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = EquipmentCalibrationManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"calibration_type": "x"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = EquipmentCalibrationManager(tmp_storage, default_config)
        item = mgr.create(
            {"calibration_type": "t-calibrat", "equipment_id": "t-equipmen", "equipment_type": "t-equipmen"}
        )
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = EquipmentCalibrationManager(tmp_storage, default_config)
        item = mgr.create(
            {"calibration_type": "t-calibrat", "equipment_id": "t-equipmen", "equipment_type": "t-equipmen"}
        )
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = EquipmentCalibrationManager(tmp_storage, default_config)
        data = {"calibration_type": "t-calibrat", "equipment_id": "t-equipmen", "equipment_type": "t-equipmen"}
        data["equipment_id"] = "X" * 110
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(data)

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = EquipmentCalibrationManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_pagination(self, tmp_storage, default_config):
        mgr = EquipmentCalibrationManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = EquipmentCalibrationManager(tmp_storage, default_config)
        mgr.create({"calibration_type": "t-calibrat", "equipment_id": "t-equipmen", "equipment_type": "t-equipmen"})
        audits = tmp_storage.load("audit_log")
        assert len(audits) >= 1

    def test_record_calibration_not_found(self, tmp_storage, default_config):
        mgr = EquipmentCalibrationManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.record_calibration("fake-id", 0.99, True)
