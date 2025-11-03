"""Tests for FleetInsuranceClaimsManager."""

import pytest

from fleet_ops.exceptions import NotFoundError, ValidationError
from fleet_ops.fleet_insurance_claims import FleetInsuranceClaimsManager


class TestFleetInsuranceClaimsManager:
    def test_create(self, tmp_storage, default_config):
        mgr = FleetInsuranceClaimsManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "claim_number": "test-claim_number",
                "claim_type": "test-claim_type",
                "incident_date": "test-incident_date",
                "vehicle_id": "test-vehicle_id",
            }
        )
        assert "id" in item
        assert "created_at" in item

    def test_create_missing_fields(self, tmp_storage, default_config):
        mgr = FleetInsuranceClaimsManager(tmp_storage, default_config)
        with pytest.raises(ValidationError, match="Missing required"):
            mgr.create({"claim_number": "x"})

    def test_update_protected_fields(self, tmp_storage, default_config):
        mgr = FleetInsuranceClaimsManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "claim_number": "test-claim_number",
                "claim_type": "test-claim_type",
                "incident_date": "test-incident_date",
                "vehicle_id": "test-vehicle_id",
            }
        )
        with pytest.raises(ValidationError, match="protected"):
            mgr.update(item["id"], {"id": "hacked"})

    def test_update_unknown_fields(self, tmp_storage, default_config):
        mgr = FleetInsuranceClaimsManager(tmp_storage, default_config)
        item = mgr.create(
            {
                "claim_number": "test-claim_number",
                "claim_type": "test-claim_type",
                "incident_date": "test-incident_date",
                "vehicle_id": "test-vehicle_id",
            }
        )
        with pytest.raises(ValidationError, match="Unknown"):
            mgr.update(item["id"], {"evil_field": "hack"})

    def test_string_length_validation(self, tmp_storage, default_config):
        mgr = FleetInsuranceClaimsManager(tmp_storage, default_config)
        data = {
            "claim_number": "test-claim_number",
            "claim_type": "test-claim_type",
            "incident_date": "test-incident_date",
            "vehicle_id": "test-vehicle_id",
        }
        data["claim_number"] = "X" * 60
        with pytest.raises(ValidationError, match="too long"):
            mgr.create(data)

    def test_delete_not_found(self, tmp_storage, default_config):
        mgr = FleetInsuranceClaimsManager(tmp_storage, default_config)
        with pytest.raises(KeyError):
            mgr.delete("nonexistent-id")

    def test_pagination_negative_offset(self, tmp_storage, default_config):
        mgr = FleetInsuranceClaimsManager(tmp_storage, default_config)
        result = mgr.list_items(offset=-5, limit=10)
        assert isinstance(result, list)

    def test_audit_trail(self, tmp_storage, default_config):
        mgr = FleetInsuranceClaimsManager(tmp_storage, default_config)
        mgr.create(
            {
                "claim_number": "test-claim_number",
                "claim_type": "test-claim_type",
                "incident_date": "test-incident_date",
                "vehicle_id": "test-vehicle_id",
            }
        )
        audits = tmp_storage.load("audit_log")
        assert len(audits) >= 1
        assert audits[0]["action"] == "create"

    def test_access_denied(self, tmp_storage):
        mgr = FleetInsuranceClaimsManager(tmp_storage, {})
        from fleet_ops.exceptions import AuthenticationError

        with pytest.raises(AuthenticationError):
            mgr.create(
                {
                    "claim_number": "test-claim_number",
                    "claim_type": "test-claim_type",
                    "incident_date": "test-incident_date",
                    "vehicle_id": "test-vehicle_id",
                }
            )

    def test_calculate_loss_ratio(self, tmp_storage, default_config):
        mgr = FleetInsuranceClaimsManager(tmp_storage, default_config)
        mgr.create(
            {
                "claim_number": "test-claim_number",
                "claim_type": "test-claim_type",
                "incident_date": "test-incident_date",
                "vehicle_id": "test-vehicle_id",
            }
        )
        result = mgr.calculate_loss_ratio(total_premiums=50000)
        assert result is not None

    def test_settle_claim_not_found(self, tmp_storage, default_config):
        mgr = FleetInsuranceClaimsManager(tmp_storage, default_config)
        with pytest.raises(NotFoundError):
            mgr.settle_claim("fake-id", 1000.0, "2025-01-01")
