import pytest

from fleet_ops.accident_reporting import AccidentReportingManager
from fleet_ops.exceptions import (
    AuthenticationError,
    NotFoundError,
    ValidationError,
)


class TestAccidentReporting:
    def test_create(self, tmp_storage, default_config):
        mgr = AccidentReportingManager(tmp_storage, default_config)
        r = mgr.create(
            {
                "report_number": "ACC-001",
                "date": "2025-05-15",
                "location": "I-95 Mile 42",
                "vehicle_id": "v-001",
            }
        )
        assert r["report_number"] == "ACC-001"
        assert "id" in r
        assert "created_at" in r

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = AccidentReportingManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"report_number": "X"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = AccidentReportingManager(tmp_storage, default_config)
        r = mgr.create(
            {
                "report_number": "ACC-001",
                "date": "2025-05-15",
                "location": "I-95 Mile 42",
                "vehicle_id": "v-001",
            }
        )
        with pytest.raises(ValueError, match="protected"):
            mgr.update(r["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = AccidentReportingManager(tmp_storage, default_config)
        r = mgr.create(
            {
                "report_number": "ACC-001",
                "date": "2025-05-15",
                "location": "I-95 Mile 42",
                "vehicle_id": "v-001",
            }
        )
        with pytest.raises(ValueError, match="Unknown"):
            mgr.update(r["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = AccidentReportingManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(
                {
                    "report_number": "X" * 150,
                    "date": "2025-05-15",
                    "location": "I-95 Mile 42",
                    "vehicle_id": "v-001",
                }
            )

    def test_add_witness(self, tmp_storage, default_config):
        mgr = AccidentReportingManager(tmp_storage, default_config)
        r = mgr.create(
            {
                "report_number": "ACC-001",
                "date": "2025-05-15",
                "location": "I-95 Mile 42",
                "vehicle_id": "v-001",
            }
        )
        result = mgr.add_witness(r["id"], "Jane Doe, 555-0199")
        assert result["witnesses"] is not None

    def test_add_witness_not_found(self, tmp_storage, default_config):
        mgr = AccidentReportingManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.add_witness("fake-id", "witness")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = AccidentReportingManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = AccidentReportingManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = AccidentReportingManager(tmp_storage, default_config)
        mgr.create(
            {
                "report_number": "ACC-001",
                "date": "2025-05-15",
                "location": "I-95 Mile 42",
                "vehicle_id": "v-001",
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_get(self, tmp_storage, default_config):
        mgr = AccidentReportingManager(tmp_storage, default_config)
        r = mgr.create(
            {
                "report_number": "ACC-001",
                "date": "2025-05-15",
                "location": "I-95 Mile 42",
                "vehicle_id": "v-001",
            }
        )
        found = mgr.get(r["id"])
        assert found is not None
        assert found["id"] == r["id"]

    def test_get_not_found(self, tmp_storage, default_config):
        mgr = AccidentReportingManager(tmp_storage, default_config)
        assert mgr.get("nonexistent") is None

    def test_delete(self, tmp_storage, default_config):
        mgr = AccidentReportingManager(tmp_storage, default_config)
        r = mgr.create(
            {
                "report_number": "ACC-001",
                "date": "2025-05-15",
                "location": "I-95 Mile 42",
                "vehicle_id": "v-001",
            }
        )
        assert mgr.delete(r["id"]) is True
        assert mgr.get(r["id"]) is None

    def test_access_denied(self, tmp_storage):
        mgr = AccidentReportingManager(tmp_storage, {})
        with pytest.raises(AuthenticationError):
            mgr.list_items()

    def test_list_items(self, tmp_storage, default_config):
        mgr = AccidentReportingManager(tmp_storage, default_config)
        mgr.create(
            {
                "report_number": "ACC-001",
                "date": "2025-05-15",
                "location": "I-95 Mile 42",
                "vehicle_id": "v-001",
            }
        )
        items = mgr.list_items()
        assert len(items) == 1
