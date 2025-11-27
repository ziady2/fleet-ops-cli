"""Tests for PartsProcurementManager."""

import pytest

from fleet_ops.parts_procurement import PartsProcurementManager
from fleet_ops.exceptions import ValidationError


class TestPartsProcurementManager:
    def test_create(self, tmp_storage, default_config):
        mgr = PartsProcurementManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "part_name": "test-part_name",
                "part_number": "test-part_number",
                "quantity": "test-quantity",
                "supplier": "test-supplier",
            }
        )
        assert "id" in item
        assert "created_at" in item

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = PartsProcurementManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"part_name": "x"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = PartsProcurementManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "part_name": "test-part_name",
                "part_number": "test-part_number",
                "quantity": "test-quantity",
                "supplier": "test-supplier",
            }
        )
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = PartsProcurementManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "part_name": "test-part_name",
                "part_number": "test-part_number",
                "quantity": "test-quantity",
                "supplier": "test-supplier",
            }
        )
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = PartsProcurementManager(tmp_storage, default_config)
        data = {
            "part_name": "test-part_name",
            "part_number": "test-part_number",
            "quantity": "test-quantity",
            "supplier": "test-supplier",
        }
        data["part_number"] = "X" * 60
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(data)

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = PartsProcurementManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = PartsProcurementManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = PartsProcurementManager(tmp_storage, default_config)
        mgr.create(
            {
                "part_name": "test-part_name",
                "part_number": "test-part_number",
                "quantity": "test-quantity",
                "supplier": "test-supplier",
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) >= 1
        assert audits[0]["action"] == "create"

    def test_access_denied(self, tmp_storage):
        mgr = PartsProcurementManager(tmp_storage, {})
        from fleet_ops.exceptions import AuthenticationError

        with pytest.raises(AuthenticationError):
            mgr.create(
                {
                    "part_name": "test-part_name",
                    "part_number": "test-part_number",
                    "quantity": "test-quantity",
                    "supplier": "test-supplier",
                }
            )

    def test_calculate_eoq(self, tmp_storage, default_config):
        mgr = PartsProcurementManager(tmp_storage, default_config)
        mgr.create(
            {
                "part_name": "test-part_name",
                "part_number": "test-part_number",
                "quantity": "test-quantity",
                "supplier": "test-supplier",
            }
        )
        result = mgr.calculate_eoq("test-part_number", 1000, 50.0, 25.0)
        assert result is not None
