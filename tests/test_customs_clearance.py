import pytest

from fleet_ops.customs_clearance import CustomsClearanceManager
from fleet_ops.exceptions import (
    AuthenticationError,
    NotFoundError,
    ValidationError,
)


class TestCustomsClearance:
    def test_create(self, tmp_storage, default_config):
        mgr = CustomsClearanceManager(tmp_storage, default_config)
        r = mgr.create(
            {
                "declaration_number": "DCL-001",
                "cargo_id": "crg-001",
                "origin_country": "US",
                "destination_country": "CA",
            }
        )
        assert r["declaration_number"] == "DCL-001"
        assert "id" in r
        assert "created_at" in r

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = CustomsClearanceManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"declaration_number": "X"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = CustomsClearanceManager(tmp_storage, default_config)
        r = mgr.create(
            {
                "declaration_number": "DCL-001",
                "cargo_id": "crg-001",
                "origin_country": "US",
                "destination_country": "CA",
            }
        )
        with pytest.raises(ValueError, match="protected"):
            mgr.update(r["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = CustomsClearanceManager(tmp_storage, default_config)
        r = mgr.create(
            {
                "declaration_number": "DCL-001",
                "cargo_id": "crg-001",
                "origin_country": "US",
                "destination_country": "CA",
            }
        )
        with pytest.raises(ValueError, match="Unknown"):
            mgr.update(r["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = CustomsClearanceManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(
                {
                    "declaration_number": "X" * 150,
                    "cargo_id": "crg-001",
                    "origin_country": "US",
                    "destination_country": "CA",
                }
            )

    def test_update_clearance_status(self, tmp_storage, default_config):
        mgr = CustomsClearanceManager(tmp_storage, default_config)
        r = mgr.create(
            {
                "declaration_number": "DCL-001",
                "cargo_id": "crg-001",
                "origin_country": "US",
                "destination_country": "CA",
            }
        )
        result = mgr.update_clearance_status(r["id"], "cleared")
        assert result["clearance_status"] == "cleared"

    def test_update_clearance_status_not_found(self, tmp_storage, default_config):
        mgr = CustomsClearanceManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.update_clearance_status("fake-id", "cleared")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = CustomsClearanceManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = CustomsClearanceManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = CustomsClearanceManager(tmp_storage, default_config)
        mgr.create(
            {
                "declaration_number": "DCL-001",
                "cargo_id": "crg-001",
                "origin_country": "US",
                "destination_country": "CA",
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_get(self, tmp_storage, default_config):
        mgr = CustomsClearanceManager(tmp_storage, default_config)
        r = mgr.create(
            {
                "declaration_number": "DCL-001",
                "cargo_id": "crg-001",
                "origin_country": "US",
                "destination_country": "CA",
            }
        )
        found = mgr.get(r["id"])
        assert found is not None
        assert found["id"] == r["id"]

    def test_get_not_found(self, tmp_storage, default_config):
        mgr = CustomsClearanceManager(tmp_storage, default_config)
        assert mgr.get("nonexistent") is None

    def test_delete(self, tmp_storage, default_config):
        mgr = CustomsClearanceManager(tmp_storage, default_config)
        r = mgr.create(
            {
                "declaration_number": "DCL-001",
                "cargo_id": "crg-001",
                "origin_country": "US",
                "destination_country": "CA",
            }
        )
        assert mgr.delete(r["id"]) is True
        assert mgr.get(r["id"]) is None

    def test_access_denied(self, tmp_storage):
        mgr = CustomsClearanceManager(tmp_storage, {})
        with pytest.raises(AuthenticationError):
            mgr.list_items()

    def test_list_items(self, tmp_storage, default_config):
        mgr = CustomsClearanceManager(tmp_storage, default_config)
        mgr.create(
            {
                "declaration_number": "DCL-001",
                "cargo_id": "crg-001",
                "origin_country": "US",
                "destination_country": "CA",
            }
        )
        items = mgr.list_items()
        assert len(items) == 1
