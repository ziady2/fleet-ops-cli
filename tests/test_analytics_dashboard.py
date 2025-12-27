import pytest

from fleet_ops.analytics_dashboard import AnalyticsDashboardManager
from fleet_ops.exceptions import (
    AuthenticationError,
    NotFoundError,
    ValidationError,
)


class TestAnalyticsDashboard:
    def test_create(self, tmp_storage, default_config):
        mgr = AnalyticsDashboardManager(tmp_storage, default_config)
        r = mgr.create(
            {
                "report_name": "Monthly Summary",
                "report_type": "monthly",
                "period_start": "2025-01-01",
                "period_end": "2025-01-31",
            }
        )
        assert r["report_name"] == "Monthly Summary"
        assert "id" in r
        assert "created_at" in r

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = AnalyticsDashboardManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"report_name": "X"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = AnalyticsDashboardManager(tmp_storage, default_config)
        r = mgr.create(
            {
                "report_name": "Monthly Summary",
                "report_type": "monthly",
                "period_start": "2025-01-01",
                "period_end": "2025-01-31",
            }
        )
        with pytest.raises(ValueError, match="protected"):
            mgr.update(r["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = AnalyticsDashboardManager(tmp_storage, default_config)
        r = mgr.create(
            {
                "report_name": "Monthly Summary",
                "report_type": "monthly",
                "period_start": "2025-01-01",
                "period_end": "2025-01-31",
            }
        )
        with pytest.raises(ValueError, match="Unknown"):
            mgr.update(r["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = AnalyticsDashboardManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(
                {
                    "report_name": "X" * 250,
                    "report_type": "monthly",
                    "period_start": "2025-01-01",
                    "period_end": "2025-01-31",
                }
            )

    def test_generate_summary(self, tmp_storage, default_config):
        mgr = AnalyticsDashboardManager(tmp_storage, default_config)
        r = mgr.create(
            {
                "report_name": "Monthly Summary",
                "report_type": "monthly",
                "period_start": "2025-01-01",
                "period_end": "2025-01-31",
            }
        )
        result = mgr.generate_summary(r["id"], "All good")
        assert result["summary"] == "All good"

    def test_generate_summary_not_found(self, tmp_storage, default_config):
        mgr = AnalyticsDashboardManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.generate_summary("fake-id", "summary")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = AnalyticsDashboardManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = AnalyticsDashboardManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = AnalyticsDashboardManager(tmp_storage, default_config)
        mgr.create(
            {
                "report_name": "Monthly Summary",
                "report_type": "monthly",
                "period_start": "2025-01-01",
                "period_end": "2025-01-31",
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_get(self, tmp_storage, default_config):
        mgr = AnalyticsDashboardManager(tmp_storage, default_config)
        r = mgr.create(
            {
                "report_name": "Monthly Summary",
                "report_type": "monthly",
                "period_start": "2025-01-01",
                "period_end": "2025-01-31",
            }
        )
        found = mgr.get(r["id"])
        assert found is not None
        assert found["id"] == r["id"]

    def test_get_not_found(self, tmp_storage, default_config):
        mgr = AnalyticsDashboardManager(tmp_storage, default_config)
        assert mgr.get("nonexistent") is None

    def test_delete(self, tmp_storage, default_config):
        mgr = AnalyticsDashboardManager(tmp_storage, default_config)
        r = mgr.create(
            {
                "report_name": "Monthly Summary",
                "report_type": "monthly",
                "period_start": "2025-01-01",
                "period_end": "2025-01-31",
            }
        )
        assert mgr.delete(r["id"]) is True
        assert mgr.get(r["id"]) is None

    def test_access_denied(self, tmp_storage):
        mgr = AnalyticsDashboardManager(tmp_storage, {})
        with pytest.raises(AuthenticationError):
            mgr.list_items()

    def test_list_items(self, tmp_storage, default_config):
        mgr = AnalyticsDashboardManager(tmp_storage, default_config)
        mgr.create(
            {
                "report_name": "Monthly Summary",
                "report_type": "monthly",
                "period_start": "2025-01-01",
                "period_end": "2025-01-31",
            }
        )
        items = mgr.list_items()
        assert len(items) == 1
