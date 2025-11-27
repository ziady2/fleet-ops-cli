import pytest

from fleet_ops.exceptions import AuthenticationError, ValidationError
from fleet_ops.performance_metrics import PerformanceMetricsManager


class TestPerformanceMetrics:
    def test_create(self, tmp_storage, default_config):
        mgr = PerformanceMetricsManager(tmp_storage, default_config)
        m = mgr.create(
            {
                "entity_id": "d-001",
                "entity_type": "driver",
                "metric_name": "on_time_delivery",
                "metric_value": 95.5,
            }
        )
        assert m["entity_id"] == "d-001"
        assert "id" in m
        assert "created_at" in m

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = PerformanceMetricsManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"entity_id": "X"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = PerformanceMetricsManager(tmp_storage, default_config)
        m = mgr.create(
            {
                "entity_id": "d-001",
                "entity_type": "driver",
                "metric_name": "on_time_delivery",
                "metric_value": 95.5,
            }
        )
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(m["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = PerformanceMetricsManager(tmp_storage, default_config)
        m = mgr.create(
            {
                "entity_id": "d-001",
                "entity_type": "driver",
                "metric_name": "on_time_delivery",
                "metric_value": 95.5,
            }
        )
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(m["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = PerformanceMetricsManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(
                {
                    "entity_id": "d-001",
                    "entity_type": "X" * 100,
                    "metric_name": "on_time_delivery",
                    "metric_value": 95.5,
                }
            )

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = PerformanceMetricsManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = PerformanceMetricsManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = PerformanceMetricsManager(tmp_storage, default_config)
        mgr.create(
            {
                "entity_id": "d-001",
                "entity_type": "driver",
                "metric_name": "on_time_delivery",
                "metric_value": 95.5,
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_get(self, tmp_storage, default_config):
        mgr = PerformanceMetricsManager(tmp_storage, default_config)
        m = mgr.create(
            {
                "entity_id": "d-001",
                "entity_type": "driver",
                "metric_name": "on_time_delivery",
                "metric_value": 95.5,
            }
        )
        found = mgr.get(m["id"])
        assert found is not None
        assert found["id"] == m["id"]

    def test_get_not_found(self, tmp_storage, default_config):
        mgr = PerformanceMetricsManager(tmp_storage, default_config)
        assert mgr.get("nonexistent") is None

    def test_delete(self, tmp_storage, default_config):
        mgr = PerformanceMetricsManager(tmp_storage, default_config)
        m = mgr.create(
            {
                "entity_id": "d-001",
                "entity_type": "driver",
                "metric_name": "on_time_delivery",
                "metric_value": 95.5,
            }
        )
        assert mgr.delete(m["id"]) is True
        assert mgr.get(m["id"]) is None

    def test_access_denied(self, tmp_storage):
        mgr = PerformanceMetricsManager(tmp_storage, {})
        with pytest.raises(AuthenticationError):
            mgr.list_items()

    def test_list_items(self, tmp_storage, default_config):
        mgr = PerformanceMetricsManager(tmp_storage, default_config)
        mgr.create(
            {
                "entity_id": "d-001",
                "entity_type": "driver",
                "metric_name": "on_time_delivery",
                "metric_value": 95.5,
            }
        )
        items = mgr.list_items()
        assert len(items) == 1
