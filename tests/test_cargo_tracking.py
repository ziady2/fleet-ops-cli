"""Tests for cargo tracking manager."""

import pytest

from fleet_ops.cargo_tracking import CargoTrackingManager
from fleet_ops.exceptions import NotFoundError, ValidationError


class TestCargoTracking:
    def test_create_shipment(self, tmp_storage, default_config):
        mgr = CargoTrackingManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "tracking_number": "TRK-001",
                "shipper_name": "Acme Corp",
                "consignee_name": "Beta Inc",
            }
        )
        assert item["tracking_number"] == "TRK-001"
        assert "id" in item

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = CargoTrackingManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"tracking_number": "X"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = CargoTrackingManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "tracking_number": "T1",
                "shipper_name": "S",
                "consignee_name": "C",
            }
        )
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = CargoTrackingManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "tracking_number": "T1",
                "shipper_name": "S",
                "consignee_name": "C",
            }
        )
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = CargoTrackingManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(
                {
                    "tracking_number": "X" * 200,
                    "shipper_name": "S",
                    "consignee_name": "C",
                }
            )

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = CargoTrackingManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = CargoTrackingManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = CargoTrackingManager(tmp_storage, default_config)
        mgr.create(
            {
                "tracking_number": "T1",
                "shipper_name": "S",
                "consignee_name": "C",
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_update_location_not_found(self, tmp_storage, default_config):
        mgr = CargoTrackingManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.update_location("fake-id", "New York")
