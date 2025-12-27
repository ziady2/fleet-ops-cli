import pytest

from fleet_ops.exceptions import (
    AuthenticationError,
    NotFoundError,
    ValidationError,
)
from fleet_ops.fuel_cards import FuelCardsManager


class TestFuelCards:
    def test_create(self, tmp_storage, default_config):
        mgr = FuelCardsManager(tmp_storage, default_config)
        c = mgr.create(
            {
                "card_number": "FC-00001",
                "provider": "FleetCard Inc",
                "vehicle_id": "v-001",
                "driver_id": "d-001",
            }
        )
        assert c["card_number"] == "FC-00001"
        assert "id" in c
        assert "created_at" in c

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = FuelCardsManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"card_number": "X"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = FuelCardsManager(tmp_storage, default_config)
        c = mgr.create(
            {
                "card_number": "FC-00001",
                "provider": "FleetCard Inc",
                "vehicle_id": "v-001",
                "driver_id": "d-001",
            }
        )
        with pytest.raises(ValueError, match="protected"):
            mgr.update(c["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = FuelCardsManager(tmp_storage, default_config)
        c = mgr.create(
            {
                "card_number": "FC-00001",
                "provider": "FleetCard Inc",
                "vehicle_id": "v-001",
                "driver_id": "d-001",
            }
        )
        with pytest.raises(ValueError, match="Unknown"):
            mgr.update(c["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = FuelCardsManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(
                {
                    "card_number": "X" * 100,
                    "provider": "FleetCard Inc",
                    "vehicle_id": "v-001",
                    "driver_id": "d-001",
                }
            )

    def test_activate_card(self, tmp_storage, default_config):
        mgr = FuelCardsManager(tmp_storage, default_config)
        c = mgr.create(
            {
                "card_number": "FC-00001",
                "provider": "FleetCard Inc",
                "vehicle_id": "v-001",
                "driver_id": "d-001",
            }
        )
        result = mgr.activate_card(c["id"])
        assert result["card_status"] == "active"

    def test_activate_card_not_found(self, tmp_storage, default_config):
        mgr = FuelCardsManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.activate_card("fake-id")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = FuelCardsManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = FuelCardsManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = FuelCardsManager(tmp_storage, default_config)
        mgr.create(
            {
                "card_number": "FC-00001",
                "provider": "FleetCard Inc",
                "vehicle_id": "v-001",
                "driver_id": "d-001",
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_get(self, tmp_storage, default_config):
        mgr = FuelCardsManager(tmp_storage, default_config)
        c = mgr.create(
            {
                "card_number": "FC-00001",
                "provider": "FleetCard Inc",
                "vehicle_id": "v-001",
                "driver_id": "d-001",
            }
        )
        found = mgr.get(c["id"])
        assert found is not None
        assert found["id"] == c["id"]

    def test_get_not_found(self, tmp_storage, default_config):
        mgr = FuelCardsManager(tmp_storage, default_config)
        assert mgr.get("nonexistent") is None

    def test_delete(self, tmp_storage, default_config):
        mgr = FuelCardsManager(tmp_storage, default_config)
        c = mgr.create(
            {
                "card_number": "FC-00001",
                "provider": "FleetCard Inc",
                "vehicle_id": "v-001",
                "driver_id": "d-001",
            }
        )
        assert mgr.delete(c["id"]) is True
        assert mgr.get(c["id"]) is None

    def test_access_denied(self, tmp_storage):
        mgr = FuelCardsManager(tmp_storage, {})
        with pytest.raises(AuthenticationError):
            mgr.list_items()

    def test_list_items(self, tmp_storage, default_config):
        mgr = FuelCardsManager(tmp_storage, default_config)
        mgr.create(
            {
                "card_number": "FC-00001",
                "provider": "FleetCard Inc",
                "vehicle_id": "v-001",
                "driver_id": "d-001",
            }
        )
        items = mgr.list_items()
        assert len(items) == 1
