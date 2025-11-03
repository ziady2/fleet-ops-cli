"""Fleet data governance and privacy management."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetDataGovernanceManager(BaseManager):
    """Fleet data governance, privacy and retention management."""

    COLLECTION_NAME = "fleet_data_governance"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"data_category", "data_owner", "classification"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("data_category", "")) > 200:
            raise ValidationError("data_category too long (max 200)")
        if len(data.get("data_owner", "")) > 200:
            raise ValidationError("data_owner too long (max 200)")
        valid_classifications = {"public", "internal", "confidential", "restricted"}
        classification = data.get("classification", "")
        if classification not in valid_classifications:
            raise ValidationError(f"Invalid classification. Must be: {valid_classifications}")

    def _allowed_fields(self) -> set:
        return {
            "access_controls",
            "classification",
            "compliance_framework",
            "data_category",
            "data_location",
            "data_owner",
            "encryption_status",
            "last_audit_date",
            "notes",
            "pii_fields_count",
            "records_count",
            "retention_period_days",
            "tags",
        }

    def governance_overview(self) -> dict:
        """Overview of data governance status."""
        items = self.list_unbound()
        by_classification: dict[str, int] = {}
        total_records = 0
        total_pii = 0
        encrypted = 0
        for item in items:
            cls = item.get("classification", "internal")
            records = int(item.get("records_count", 0))
            pii = int(item.get("pii_fields_count", 0))
            enc = item.get("encryption_status", "")
            by_classification[cls] = by_classification.get(cls, 0) + 1
            total_records += records
            total_pii += pii
            if enc == "encrypted":
                encrypted += 1
        total = len(items)
        return {
            "total_data_categories": total,
            "total_records": total_records,
            "total_pii_fields": total_pii,
            "encrypted_pct": (round(encrypted / total * 100, 1) if total > 0 else 0.0),
            "by_classification": by_classification,
        }

    def retention_analysis(self) -> dict:
        """Analyze data retention policies."""
        items = self.list_unbound()
        by_retention: dict[str, int] = {}
        no_retention = 0
        for item in items:
            days = int(item.get("retention_period_days", 0))
            if days == 0:
                no_retention += 1
            elif days <= 90:
                by_retention["0-90 days"] = by_retention.get("0-90 days", 0) + 1
            elif days <= 365:
                by_retention["91-365 days"] = by_retention.get("91-365 days", 0) + 1
            else:
                by_retention["365+ days"] = by_retention.get("365+ days", 0) + 1
        return {"by_retention_period": by_retention, "no_retention_policy": no_retention}

    def privacy_impact(self) -> dict:
        """Assess privacy impact across data categories."""
        items = self.list_unbound()
        high_risk: list[dict] = []
        for item in items:
            pii = int(item.get("pii_fields_count", 0))
            cls = item.get("classification", "internal")
            enc = item.get("encryption_status", "")
            if pii > 0 and cls in ("confidential", "restricted"):
                risk_score = pii * (2 if enc != "encrypted" else 1)
                high_risk.append(
                    {
                        "data_category": item.get("data_category", ""),
                        "classification": cls,
                        "pii_fields": pii,
                        "encrypted": enc == "encrypted",
                        "risk_score": risk_score,
                    }
                )
        high_risk.sort(key=lambda x: x["risk_score"], reverse=True)
        return {"high_risk_categories": high_risk[:10]}

    def audit_status(self) -> dict:
        """Check data audit status."""
        items = self.list_unbound()
        audited = 0
        not_audited = 0
        audit_dates: list[dict] = []
        for item in items:
            last_audit = item.get("last_audit_date", "")
            if last_audit:
                audited += 1
                audit_dates.append(
                    {
                        "data_category": item.get("data_category", ""),
                        "last_audit": last_audit,
                    }
                )
            else:
                not_audited += 1
        audit_dates.sort(key=lambda x: x["last_audit"])
        return {
            "audited": audited,
            "not_audited": not_audited,
            "oldest_audits": audit_dates[:10],
        }

    def update_classification(self, record_id: str, classification: str) -> dict:
        """Update data classification."""
        valid = {"public", "internal", "confidential", "restricted"}
        if classification not in valid:
            raise ValidationError(f"Invalid classification. Must be: {valid}")
        with self._guarded_write("update_classification", record_id) as items:
            item = next((i for i in items if i["id"] == record_id), None)
            if not item:
                raise NotFoundError(f"Record {record_id} not found")
            item["classification"] = classification
            item["updated_at"] = current_timestamp()
        self._audit("update_classification", record_id, {"classification": classification})
        return item
