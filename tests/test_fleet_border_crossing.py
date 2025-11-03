"""Tests for fleet border crossing."""

import pytest

from fleet_ops.exceptions import NotFoundError, ValidationError
from fleet_ops.fleet_border_crossing import FleetBorderCrossingManager


class TestFleetBorderCrossing:
    def test_create(self, tmp_storage, default_config):
        mgr = FleetBorderCrossingManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "crossing_point": "Buffalo-Niagara",
                "origin_country": "US",
                "destination_country": "CA",
            }
        )
        assert item["crossing_point"] == "Buffalo-Niagara"
        assert "id" in item

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = FleetBorderCrossingManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"crossing_point": "X"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = FleetBorderCrossingManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "crossing_point": "Buffalo-Niagara",
                "origin_country": "US",
                "destination_country": "CA",
            }
        )
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = FleetBorderCrossingManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "crossing_point": "Buffalo-Niagara",
                "origin_country": "US",
                "destination_country": "CA",
            }
        )
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = FleetBorderCrossingManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(
                {
                    "crossing_point": "X" * 300,
                    "origin_country": "US",
                    "destination_country": "CA",
                }
            )

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = FleetBorderCrossingManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = FleetBorderCrossingManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = FleetBorderCrossingManager(tmp_storage, default_config)
        mgr.create(
            {
                "crossing_point": "Buffalo-Niagara",
                "origin_country": "US",
                "destination_country": "CA",
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_record_crossing_not_found(self, tmp_storage, default_config):
        mgr = FleetBorderCrossingManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.record_crossing("fake-id", 45.0)
