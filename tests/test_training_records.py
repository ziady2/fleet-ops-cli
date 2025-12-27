import pytest

from fleet_ops.exceptions import (
    AuthenticationError,
    NotFoundError,
    ValidationError,
)
from fleet_ops.training_records import TrainingRecordsManager


class TestTrainingRecords:
    def test_create(self, tmp_storage, default_config):
        mgr = TrainingRecordsManager(tmp_storage, default_config)
        r = mgr.create(
            {
                "driver_id": "d-001",
                "training_type": "safety",
                "training_date": "2025-02-01",
                "trainer": "Safety Corp",
            }
        )
        assert r["driver_id"] == "d-001"
        assert "id" in r
        assert "created_at" in r

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = TrainingRecordsManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"driver_id": "X"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = TrainingRecordsManager(tmp_storage, default_config)
        r = mgr.create(
            {
                "driver_id": "d-001",
                "training_type": "safety",
                "training_date": "2025-02-01",
                "trainer": "Safety Corp",
            }
        )
        with pytest.raises(ValueError, match="protected"):
            mgr.update(r["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = TrainingRecordsManager(tmp_storage, default_config)
        r = mgr.create(
            {
                "driver_id": "d-001",
                "training_type": "safety",
                "training_date": "2025-02-01",
                "trainer": "Safety Corp",
            }
        )
        with pytest.raises(ValueError, match="Unknown"):
            mgr.update(r["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = TrainingRecordsManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(
                {
                    "driver_id": "d-001",
                    "training_type": "X" * 150,
                    "training_date": "2025-02-01",
                    "trainer": "Safety Corp",
                }
            )

    def test_record_completion(self, tmp_storage, default_config):
        mgr = TrainingRecordsManager(tmp_storage, default_config)
        r = mgr.create(
            {
                "driver_id": "d-001",
                "training_type": "safety",
                "training_date": "2025-02-01",
                "trainer": "Safety Corp",
            }
        )
        result = mgr.record_completion(r["id"], 85.0)
        assert result["score"] == 85.0

    def test_record_completion_not_found(self, tmp_storage, default_config):
        mgr = TrainingRecordsManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.record_completion("fake-id", 85.0)

    def test_record_completion_validation(self, tmp_storage, default_config):
        mgr = TrainingRecordsManager(tmp_storage, default_config)
        r = mgr.create(
            {
                "driver_id": "d-001",
                "training_type": "safety",
                "training_date": "2025-02-01",
                "trainer": "Safety Corp",
            }
        )
        with pytest.raises(ValidationError, match="between 0 and 100"):
            mgr.record_completion(r["id"], 150)

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = TrainingRecordsManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = TrainingRecordsManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = TrainingRecordsManager(tmp_storage, default_config)
        mgr.create(
            {
                "driver_id": "d-001",
                "training_type": "safety",
                "training_date": "2025-02-01",
                "trainer": "Safety Corp",
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_get(self, tmp_storage, default_config):
        mgr = TrainingRecordsManager(tmp_storage, default_config)
        r = mgr.create(
            {
                "driver_id": "d-001",
                "training_type": "safety",
                "training_date": "2025-02-01",
                "trainer": "Safety Corp",
            }
        )
        found = mgr.get(r["id"])
        assert found is not None
        assert found["id"] == r["id"]

    def test_get_not_found(self, tmp_storage, default_config):
        mgr = TrainingRecordsManager(tmp_storage, default_config)
        assert mgr.get("nonexistent") is None

    def test_delete(self, tmp_storage, default_config):
        mgr = TrainingRecordsManager(tmp_storage, default_config)
        r = mgr.create(
            {
                "driver_id": "d-001",
                "training_type": "safety",
                "training_date": "2025-02-01",
                "trainer": "Safety Corp",
            }
        )
        assert mgr.delete(r["id"]) is True
        assert mgr.get(r["id"]) is None

    def test_access_denied(self, tmp_storage):
        mgr = TrainingRecordsManager(tmp_storage, {})
        with pytest.raises(AuthenticationError):
            mgr.list_items()

    def test_list_items(self, tmp_storage, default_config):
        mgr = TrainingRecordsManager(tmp_storage, default_config)
        mgr.create(
            {
                "driver_id": "d-001",
                "training_type": "safety",
                "training_date": "2025-02-01",
                "trainer": "Safety Corp",
            }
        )
        items = mgr.list_items()
        assert len(items) == 1
