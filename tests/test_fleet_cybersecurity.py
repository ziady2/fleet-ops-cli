"""Tests for fleet cybersecurity manager."""

import pytest

from fleet_ops.exceptions import NotFoundError, ValidationError
from fleet_ops.fleet_cybersecurity import FleetCybersecurityManager


class TestFleetCybersecurity:
    def test_create_threat(self, tmp_storage, default_config):
        mgr = FleetCybersecurityManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "threat_type": "malware",
                "source": "external_network",
                "severity": "high",
            }
        )
        assert item["threat_type"] == "malware"
        assert "id" in item

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = FleetCybersecurityManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"threat_type": "X"})

    def test_create_invalid_severity(self, tmp_storage, default_config):
        mgr = FleetCybersecurityManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="severity must be"):
            mgr.create(
                {
                    "threat_type": "X",
                    "source": "Y",
                    "severity": "extreme",
                }
            )

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = FleetCybersecurityManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "threat_type": "phishing",
                "source": "email",
                "severity": "medium",
            }
        )
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = FleetCybersecurityManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "threat_type": "phishing",
                "source": "email",
                "severity": "medium",
            }
        )
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = FleetCybersecurityManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(
                {
                    "threat_type": "X" * 300,
                    "source": "Y",
                    "severity": "low",
                }
            )

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = FleetCybersecurityManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = FleetCybersecurityManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = FleetCybersecurityManager(tmp_storage, default_config)
        mgr.create(
            {
                "threat_type": "ddos",
                "source": "botnet",
                "severity": "critical",
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) == 1
        assert audits[0]["action"] == "create"

    def test_mark_contained_not_found(self, tmp_storage, default_config):
        mgr = FleetCybersecurityManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.mark_contained("fake-id", "Blocked IP")
