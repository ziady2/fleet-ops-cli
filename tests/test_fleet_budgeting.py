"""Tests for FleetBudgetingManager."""

import pytest

from fleet_ops.fleet_budgeting import FleetBudgetingManager
from fleet_ops.exceptions import NotFoundError, ValidationError


class TestFleetBudgetingManager:
    def test_create(self, tmp_storage, default_config):
        mgr = FleetBudgetingManager(tmp_storage, default_config)
        item = mgr.create({"budget_name": "test-budget_name", "department": "test-department", "fiscal_year": "2024"})
        assert "id" in item
        assert "created_at" in item

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = FleetBudgetingManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"budget_name": "x"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = FleetBudgetingManager(tmp_storage, default_config)
        item = mgr.create({"budget_name": "test-budget_name", "department": "test-department", "fiscal_year": "2024"})
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = FleetBudgetingManager(tmp_storage, default_config)
        item = mgr.create({"budget_name": "test-budget_name", "department": "test-department", "fiscal_year": "2024"})
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = FleetBudgetingManager(tmp_storage, default_config)
        data = {"budget_name": "test-budget_name", "department": "test-department", "fiscal_year": "2024"}
        data["budget_name"] = "X" * 210
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(data)

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = FleetBudgetingManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = FleetBudgetingManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = FleetBudgetingManager(tmp_storage, default_config)
        mgr.create({"budget_name": "test-budget_name", "department": "test-department", "fiscal_year": "2024"})
        audits = tmp_storage.load("audit_log")
        assert len(audits) >= 1
        assert audits[0]["action"] == "create"

    def test_access_denied(self, tmp_storage):
        mgr = FleetBudgetingManager(tmp_storage, {})
        from fleet_ops.exceptions import AuthenticationError

        with pytest.raises(AuthenticationError):
            mgr.create({"budget_name": "test-budget_name", "department": "test-department", "fiscal_year": "2024"})

    def test_budget_vs_actual(self, tmp_storage, default_config):
        mgr = FleetBudgetingManager(tmp_storage, default_config)
        item = mgr.create(
            {"budget_name": "test-budget_name", "department": "test-department", "fiscal_year": "2024"}
        )
        result = mgr.budget_vs_actual(item["id"])
        assert result is not None

    def test_allocate_budget_not_found(self, tmp_storage, default_config):
        mgr = FleetBudgetingManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.allocate_budget("fake-id", "fuel", 5000.0)
