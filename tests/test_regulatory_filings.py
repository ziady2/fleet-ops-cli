import pytest

from fleet_ops.exceptions import ValidationError
from fleet_ops.regulatory_filings import RegulatoryFilingsManager


class TestRegulatoryFilings:
    def test_create(self, tmp_storage, default_config):
        mgr = RegulatoryFilingsManager(tmp_storage, default_config)
        result = mgr.create(
            {
                "due_date": "2025-01-15",
                "entity_name": "test_entity_name",
                "filing_type": "test_filing_type",
                "jurisdiction": "test_jurisdiction",
            }
        )
        assert "id" in result
        assert "created_at" in result

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = RegulatoryFilingsManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"name": "x"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = RegulatoryFilingsManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "due_date": "2025-01-15",
                "entity_name": "test_entity_name",
                "filing_type": "test_filing_type",
                "jurisdiction": "test_jurisdiction",
            }
        )
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = RegulatoryFilingsManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "due_date": "2025-01-15",
                "entity_name": "test_entity_name",
                "filing_type": "test_filing_type",
                "jurisdiction": "test_jurisdiction",
            }
        )
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = RegulatoryFilingsManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(
                {
                    "due_date": "2025-01-15",
                    "entity_name": "test_entity_name",
                    "filing_type": "X" * 110,
                    "jurisdiction": "test_jurisdiction",
                }
            )

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = RegulatoryFilingsManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_list_items(self, tmp_storage, default_config):
        mgr = RegulatoryFilingsManager(tmp_storage, default_config)
        mgr.create(
            {
                "due_date": "2025-01-15",
                "entity_name": "test_entity_name",
                "filing_type": "test_filing_type",
                "jurisdiction": "test_jurisdiction",
            }
        )
        result = mgr.list_items()
        assert len(result) == 1

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = RegulatoryFilingsManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = RegulatoryFilingsManager(tmp_storage, default_config)
        mgr.create(
            {
                "due_date": "2025-01-15",
                "entity_name": "test_entity_name",
                "filing_type": "test_filing_type",
                "jurisdiction": "test_jurisdiction",
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_get(self, tmp_storage, default_config):
        mgr = RegulatoryFilingsManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "due_date": "2025-01-15",
                "entity_name": "test_entity_name",
                "filing_type": "test_filing_type",
                "jurisdiction": "test_jurisdiction",
            }
        )
        found = mgr.get(item["id"])
        assert found["id"] == item["id"]

    def test_get_not_found(self, tmp_storage, default_config):
        mgr = RegulatoryFilingsManager(tmp_storage, default_config)
        assert mgr.get("nonexistent") is None

    def test_access_denied(self, tmp_storage):
        mgr = RegulatoryFilingsManager(tmp_storage, {})
        from fleet_ops.exceptions import AuthenticationError

        with pytest.raises(AuthenticationError):
            mgr.list_unbound()
