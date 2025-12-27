import pytest

from fleet_ops.cost_analysis import CostAnalysisManager
from fleet_ops.exceptions import (
    AuthenticationError,
    NotFoundError,
    ValidationError,
)


class TestCostAnalysis:
    def test_create(self, tmp_storage, default_config):
        mgr = CostAnalysisManager(tmp_storage, default_config)
        c = mgr.create(
            {
                "category": "fuel",
                "amount": 500.0,
                "date": "2025-03-15",
                "description": "Monthly fuel",
            }
        )
        assert c["category"] == "fuel"
        assert "id" in c
        assert "created_at" in c

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = CostAnalysisManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"category": "X"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = CostAnalysisManager(tmp_storage, default_config)
        c = mgr.create(
            {
                "category": "fuel",
                "amount": 500.0,
                "date": "2025-03-15",
                "description": "Monthly fuel",
            }
        )
        with pytest.raises(ValueError, match="protected"):
            mgr.update(c["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = CostAnalysisManager(tmp_storage, default_config)
        c = mgr.create(
            {
                "category": "fuel",
                "amount": 500.0,
                "date": "2025-03-15",
                "description": "Monthly fuel",
            }
        )
        with pytest.raises(ValueError, match="Unknown"):
            mgr.update(c["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = CostAnalysisManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(
                {
                    "category": "fuel",
                    "amount": 500.0,
                    "date": "2025-03-15",
                    "description": "X" * 550,
                }
            )

    def test_approve_cost(self, tmp_storage, default_config):
        mgr = CostAnalysisManager(tmp_storage, default_config)
        c = mgr.create(
            {
                "category": "fuel",
                "amount": 500.0,
                "date": "2025-03-15",
                "description": "Monthly fuel",
            }
        )
        result = mgr.approve_cost(c["id"], "Manager A")
        assert result["approved_by"] == "Manager A"

    def test_approve_cost_not_found(self, tmp_storage, default_config):
        mgr = CostAnalysisManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.approve_cost("fake-id", "Manager A")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = CostAnalysisManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = CostAnalysisManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = CostAnalysisManager(tmp_storage, default_config)
        mgr.create(
            {
                "category": "fuel",
                "amount": 500.0,
                "date": "2025-03-15",
                "description": "Monthly fuel",
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_get(self, tmp_storage, default_config):
        mgr = CostAnalysisManager(tmp_storage, default_config)
        c = mgr.create(
            {
                "category": "fuel",
                "amount": 500.0,
                "date": "2025-03-15",
                "description": "Monthly fuel",
            }
        )
        found = mgr.get(c["id"])
        assert found is not None
        assert found["id"] == c["id"]

    def test_get_not_found(self, tmp_storage, default_config):
        mgr = CostAnalysisManager(tmp_storage, default_config)
        assert mgr.get("nonexistent") is None

    def test_delete(self, tmp_storage, default_config):
        mgr = CostAnalysisManager(tmp_storage, default_config)
        c = mgr.create(
            {
                "category": "fuel",
                "amount": 500.0,
                "date": "2025-03-15",
                "description": "Monthly fuel",
            }
        )
        assert mgr.delete(c["id"]) is True
        assert mgr.get(c["id"]) is None

    def test_access_denied(self, tmp_storage):
        mgr = CostAnalysisManager(tmp_storage, {})
        with pytest.raises(AuthenticationError):
            mgr.list_items()

    def test_list_items(self, tmp_storage, default_config):
        mgr = CostAnalysisManager(tmp_storage, default_config)
        mgr.create(
            {
                "category": "fuel",
                "amount": 500.0,
                "date": "2025-03-15",
                "description": "Monthly fuel",
            }
        )
        items = mgr.list_items()
        assert len(items) == 1
