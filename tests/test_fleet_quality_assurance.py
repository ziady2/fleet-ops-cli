"""Tests for FleetQualityAssuranceManager."""

import pytest

from fleet_ops.fleet_quality_assurance import FleetQualityAssuranceManager
from fleet_ops.exceptions import NotFoundError, ValidationError


class TestFleetQualityAssuranceManager:
    def test_create(self, tmp_storage, default_config):
        mgr = FleetQualityAssuranceManager(tmp_storage, default_config)
        item = mgr.create({"inspection_type": "t-inspecti", "inspector_name": "t-inspecto", "vehicle_id": "t-vehicle_"})
        assert "id" in item
        assert "created_at" in item

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = FleetQualityAssuranceManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"inspection_type": "x"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = FleetQualityAssuranceManager(tmp_storage, default_config)
        item = mgr.create({"inspection_type": "t-inspecti", "inspector_name": "t-inspecto", "vehicle_id": "t-vehicle_"})
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = FleetQualityAssuranceManager(tmp_storage, default_config)
        item = mgr.create({"inspection_type": "t-inspecti", "inspector_name": "t-inspecto", "vehicle_id": "t-vehicle_"})
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = FleetQualityAssuranceManager(tmp_storage, default_config)
        data = {"inspection_type": "t-inspecti", "inspector_name": "t-inspecto", "vehicle_id": "t-vehicle_"}
        data["inspection_type"] = "X" * 110
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(data)

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = FleetQualityAssuranceManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_pagination(self, tmp_storage, default_config):
        mgr = FleetQualityAssuranceManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = FleetQualityAssuranceManager(tmp_storage, default_config)
        mgr.create({"inspection_type": "t-inspecti", "inspector_name": "t-inspecto", "vehicle_id": "t-vehicle_"})
        audits = tmp_storage.load("audit_log")
        assert len(audits) >= 1

    def test_certify_vehicle_not_found(self, tmp_storage, default_config):
        mgr = FleetQualityAssuranceManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.certify_vehicle("fake-id", "2030-01-01")
