"""Tests for delivery tracking workflows."""

import pytest

from fleet_ops.delivery_tracking import DeliveryTrackingManager
from fleet_ops.delivery_tracking_workflows import (
    archive_delivery,
    batch_create_deliveries,
    bulk_update_deliveries,
    cleanup_old_deliveries,
    export_deliveries_report,
    find_duplicate_deliveries,
    restore_delivery,
    search_deliveries,
)
from fleet_ops.exceptions import NotFoundError, ValidationError


class TestBatchCreate:
    def test_success(self, tmp_storage, default_config):
        mgr = DeliveryTrackingManager(tmp_storage, default_config)
        items = [
            {"destination": "val0", "recipient": "val1", "tracking_number": "val2", "vehicle_id": "val3"},
            {"destination": "val0b", "recipient": "val1b", "tracking_number": "val2b", "vehicle_id": "val3b"},
        ]
        result = batch_create_deliveries(mgr, items)
        assert len(result["created"]) == 2
        assert result["errors"] == []

    def test_partial_failure(self, tmp_storage, default_config):
        mgr = DeliveryTrackingManager(tmp_storage, default_config)
        items = [{"destination": "val", "recipient": "val", "tracking_number": "val", "vehicle_id": "val"}, {}]
        result = batch_create_deliveries(mgr, items)
        assert len(result["created"]) == 1
        assert len(result["errors"]) == 1


class TestArchiveRestore:
    def test_archive(self, tmp_storage, default_config):
        mgr = DeliveryTrackingManager(tmp_storage, default_config)
        item = mgr.create({"destination": "v", "recipient": "v", "tracking_number": "v", "vehicle_id": "v"})
        result = archive_delivery(mgr, item["id"], reason="test")
        assert result["archived"] is True

    def test_archive_not_found(self, tmp_storage, default_config):
        mgr = DeliveryTrackingManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            archive_delivery(mgr, "nonexistent")

    def test_restore(self, tmp_storage, default_config):
        mgr = DeliveryTrackingManager(tmp_storage, default_config)
        item = mgr.create({"destination": "v", "recipient": "v", "tracking_number": "v", "vehicle_id": "v"})
        archive_delivery(mgr, item["id"])
        result = restore_delivery(mgr, item["id"])
        assert result["archived"] is False

    def test_restore_not_archived(self, tmp_storage, default_config):
        mgr = DeliveryTrackingManager(tmp_storage, default_config)
        item = mgr.create({"destination": "v", "recipient": "v", "tracking_number": "v", "vehicle_id": "v"})
        with pytest.raises(ValidationError):
            restore_delivery(mgr, item["id"])


class TestBulkUpdate:
    def test_bulk(self, tmp_storage, default_config):
        mgr = DeliveryTrackingManager(tmp_storage, default_config)
        item = mgr.create({"destination": "v", "recipient": "v", "tracking_number": "v", "vehicle_id": "v"})
        result = bulk_update_deliveries(mgr, [{"id": item["id"], "data": {}}])
        assert len(result["updated"]) == 1


class TestSearch:
    def test_search(self, tmp_storage, default_config):
        mgr = DeliveryTrackingManager(tmp_storage, default_config)
        mgr.create({"destination": "v", "recipient": "v", "tracking_number": "v", "vehicle_id": "v"})
        result = search_deliveries(mgr, {"destination": "v"})
        assert len(result) == 1


class TestDuplicates:
    def test_find(self, tmp_storage, default_config):
        mgr = DeliveryTrackingManager(tmp_storage, default_config)
        mgr.create({"destination": "same", "recipient": "same", "tracking_number": "same", "vehicle_id": "same"})
        mgr.create({"destination": "same", "recipient": "same", "tracking_number": "same", "vehicle_id": "same"})
        result = find_duplicate_deliveries(mgr, "destination")
        assert len(result) >= 1


class TestExport:
    def test_json_export(self, tmp_storage, default_config):
        mgr = DeliveryTrackingManager(tmp_storage, default_config)
        mgr.create({"destination": "v", "recipient": "v", "tracking_number": "v", "vehicle_id": "v"})
        result = export_deliveries_report(mgr, "json")
        assert "v" in result

    def test_summary_export(self, tmp_storage, default_config):
        mgr = DeliveryTrackingManager(tmp_storage, default_config)
        mgr.create({"destination": "v", "recipient": "v", "tracking_number": "v", "vehicle_id": "v"})
        result = export_deliveries_report(mgr, "summary")
        assert "Total" in result

    def test_invalid_format(self, tmp_storage, default_config):
        mgr = DeliveryTrackingManager(tmp_storage, default_config)
        with pytest.raises(ValidationError):
            export_deliveries_report(mgr, "xml")


class TestCleanup:
    def test_cleanup(self, tmp_storage, default_config):
        mgr = DeliveryTrackingManager(tmp_storage, default_config)
        mgr.create(
            {
                "destination": "v",
                "recipient": "v",
                "tracking_number": "v",
                "vehicle_id": "v",
                "estimated_delivery": "2020-01-01",
            }
        )
        result = cleanup_old_deliveries(mgr, "2023-01-01")
        assert result["deleted"] == 1
