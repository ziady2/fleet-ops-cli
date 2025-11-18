"""Tests for fuel cards workflows."""

import pytest

from fleet_ops.exceptions import NotFoundError, ValidationError
from fleet_ops.fuel_cards import FuelCardsManager
from fleet_ops.fuel_cards_workflows import (
    archive_fuel_card,
    batch_create_fuel_cards,
    bulk_update_fuel_cards,
    cleanup_old_fuel_cards,
    export_fuel_cards_report,
    find_duplicate_fuel_cards,
    restore_fuel_card,
    search_fuel_cards,
)


class TestBatchCreate:
    def test_success(self, tmp_storage, default_config):
        mgr = FuelCardsManager(tmp_storage, default_config)
        items = [
            {"card_number": "val0", "driver_id": "val1", "provider": "val2", "vehicle_id": "val3"},
            {"card_number": "val0b", "driver_id": "val1b", "provider": "val2b", "vehicle_id": "val3b"},
        ]
        result = batch_create_fuel_cards(mgr, items)
        assert len(result["created"]) == 2
        assert result["errors"] == []

    def test_partial_failure(self, tmp_storage, default_config):
        mgr = FuelCardsManager(tmp_storage, default_config)
        items = [{"card_number": "val", "driver_id": "val", "provider": "val", "vehicle_id": "val"}, {}]
        result = batch_create_fuel_cards(mgr, items)
        assert len(result["created"]) == 1
        assert len(result["errors"]) == 1


class TestArchiveRestore:
    def test_archive(self, tmp_storage, default_config):
        mgr = FuelCardsManager(tmp_storage, default_config)
        item = mgr.create({"card_number": "v", "driver_id": "v", "provider": "v", "vehicle_id": "v"})
        result = archive_fuel_card(mgr, item["id"], reason="test")
        assert result["archived"] is True

    def test_archive_not_found(self, tmp_storage, default_config):
        mgr = FuelCardsManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            archive_fuel_card(mgr, "nonexistent")

    def test_restore(self, tmp_storage, default_config):
        mgr = FuelCardsManager(tmp_storage, default_config)
        item = mgr.create({"card_number": "v", "driver_id": "v", "provider": "v", "vehicle_id": "v"})
        archive_fuel_card(mgr, item["id"])
        result = restore_fuel_card(mgr, item["id"])
        assert result["archived"] is False

    def test_restore_not_archived(self, tmp_storage, default_config):
        mgr = FuelCardsManager(tmp_storage, default_config)
        item = mgr.create({"card_number": "v", "driver_id": "v", "provider": "v", "vehicle_id": "v"})
        with pytest.raises(ValidationError):
            restore_fuel_card(mgr, item["id"])


class TestBulkUpdate:
    def test_bulk(self, tmp_storage, default_config):
        mgr = FuelCardsManager(tmp_storage, default_config)
        item = mgr.create({"card_number": "v", "driver_id": "v", "provider": "v", "vehicle_id": "v"})
        result = bulk_update_fuel_cards(mgr, [{"id": item["id"], "data": {}}])
        assert len(result["updated"]) == 1


class TestSearch:
    def test_search(self, tmp_storage, default_config):
        mgr = FuelCardsManager(tmp_storage, default_config)
        mgr.create({"card_number": "v", "driver_id": "v", "provider": "v", "vehicle_id": "v"})
        result = search_fuel_cards(mgr, {"card_number": "v"})
        assert len(result) == 1


class TestDuplicates:
    def test_find(self, tmp_storage, default_config):
        mgr = FuelCardsManager(tmp_storage, default_config)
        mgr.create({"card_number": "same", "driver_id": "same", "provider": "same", "vehicle_id": "same"})
        mgr.create({"card_number": "same", "driver_id": "same", "provider": "same", "vehicle_id": "same"})
        result = find_duplicate_fuel_cards(mgr, "card_number")
        assert len(result) >= 1


class TestExport:
    def test_json_export(self, tmp_storage, default_config):
        mgr = FuelCardsManager(tmp_storage, default_config)
        mgr.create({"card_number": "v", "driver_id": "v", "provider": "v", "vehicle_id": "v"})
        result = export_fuel_cards_report(mgr, "json")
        assert "v" in result

    def test_summary_export(self, tmp_storage, default_config):
        mgr = FuelCardsManager(tmp_storage, default_config)
        mgr.create({"card_number": "v", "driver_id": "v", "provider": "v", "vehicle_id": "v"})
        result = export_fuel_cards_report(mgr, "summary")
        assert "Total" in result

    def test_invalid_format(self, tmp_storage, default_config):
        mgr = FuelCardsManager(tmp_storage, default_config)
        with pytest.raises(ValidationError):
            export_fuel_cards_report(mgr, "xml")


class TestCleanup:
    def test_cleanup(self, tmp_storage, default_config):
        mgr = FuelCardsManager(tmp_storage, default_config)
        mgr.create(
            {"card_number": "v", "driver_id": "v", "provider": "v", "vehicle_id": "v", "expiry_date": "2020-01-01"}
        )
        result = cleanup_old_fuel_cards(mgr, "2023-01-01")
        assert result["deleted"] == 1
