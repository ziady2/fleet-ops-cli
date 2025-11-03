"""Domain manager for regulatory filings."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp, parse_date
from .validators import sanitize_text


class RegulatoryFilingsManager(BaseManager):
    """Manager for regulatory filings operations."""

    COLLECTION_NAME = "regulatory_filings"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"filing_type", "jurisdiction", "entity_name", "due_date"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(str(data.get("filing_type", ""))) > 100:
            raise ValidationError("filing_type too long (max 100)")
        if len(str(data.get("jurisdiction", ""))) > 100:
            raise ValidationError("jurisdiction too long (max 100)")
        if len(str(data.get("entity_name", ""))) > 200:
            raise ValidationError("entity_name too long (max 200)")
        if len(str(data.get("filing_number", ""))) > 50:
            raise ValidationError("filing_number too long (max 50)")
        if len(str(data.get("preparer", ""))) > 100:
            raise ValidationError("preparer too long (max 100)")
        if len(str(data.get("notes", ""))) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        return {
            "jurisdiction",
            "filing_number",
            "entity_name",
            "attachments_count",
            "notes",
            "preparer",
            "due_date",
            "filing_fee",
            "filing_type",
        }

    def submit_filing(self, filing_id: str, submission_ref: str) -> dict:
        """Submit a regulatory filing with a submission reference."""
        if len(submission_ref) > 100:
            raise ValidationError("submission_ref too long (max 100)")
        with self._guarded_write("submit_filing", filing_id) as items:
            filing = next((f for f in items if f["id"] == filing_id), None)
            if not filing:
                raise NotFoundError(f"Filing {filing_id} not found")
            if filing.get("submitted"):
                raise ValidationError("Filing already submitted")
            filing["submitted"] = True
            filing["submission_ref"] = submission_ref
            filing["submitted_at"] = current_timestamp()
            filing["updated_at"] = current_timestamp()
        self._audit("submit_filing", filing_id, {"ref": submission_ref})
        return filing

    def record_acceptance(self, filing_id: str, acceptance_number: str) -> dict:
        """Record that a filing was accepted by the regulatory body."""
        if len(acceptance_number) > 100:
            raise ValidationError("acceptance_number too long (max 100)")
        with self._guarded_write("record_acceptance", filing_id) as items:
            filing = next((f for f in items if f["id"] == filing_id), None)
            if not filing:
                raise NotFoundError(f"Filing {filing_id} not found")
            if not filing.get("submitted"):
                raise ValidationError("Cannot accept a filing that has not been submitted")
            filing["accepted"] = True
            filing["acceptance_number"] = acceptance_number
            filing["accepted_at"] = current_timestamp()
            filing["updated_at"] = current_timestamp()
        self._audit("record_acceptance", filing_id, {"number": acceptance_number})
        return filing

    def get_upcoming_filings(self, days_ahead: int = 30) -> list[dict]:
        """Get filings due within the next N days."""
        if days_ahead < 0:
            raise ValidationError("days_ahead cannot be negative")
        from datetime import datetime, timedelta

        cutoff = (datetime.utcnow() + timedelta(days=days_ahead)).isoformat()
        now = datetime.utcnow().isoformat()
        filings = self.list_unbound()
        return [
            f
            for f in filings
            if not f.get("submitted") and f.get("due_date", "") >= now and f.get("due_date", "") <= cutoff
        ]

    def get_overdue_filings(self) -> list[dict]:
        """Get all filings that are past due and not submitted."""
        from datetime import datetime

        now = datetime.utcnow().isoformat()
        filings = self.list_unbound()
        return [f for f in filings if not f.get("submitted") and f.get("due_date", "") < now]

    def calculate_penalties(self, filing_id: str) -> dict:
        """Calculate late-filing penalties based on jurisdiction rules."""
        filings = self.list_unbound()
        filing = next((f for f in filings if f["id"] == filing_id), None)
        if not filing:
            raise NotFoundError(f"Filing {filing_id} not found")
        due = filing.get("due_date", "")
        submitted = filing.get("submitted_at", "")
        if not submitted or not due:
            return {"filing_id": filing_id, "penalty": 0.0, "days_late": 0, "status": "not_applicable"}
        due_dt = parse_date(due)
        sub_dt = parse_date(submitted)
        days_late = max(0, (sub_dt - due_dt).days)
        base_fee = filing.get("filing_fee", 0.0)
        if days_late == 0:
            penalty = 0.0
        elif days_late <= 30:
            penalty = base_fee * 0.05
        elif days_late <= 90:
            penalty = base_fee * 0.15
        else:
            penalty = base_fee * 0.25 + (days_late - 90) * 10.0
        return {
            "filing_id": filing_id,
            "days_late": days_late,
            "base_fee": round(base_fee, 2),
            "penalty": round(penalty, 2),
            "total_due": round(base_fee + penalty, 2),
        }

    def filing_compliance_summary(self, jurisdiction: str) -> dict:
        """Generate a compliance summary for a jurisdiction."""
        if len(jurisdiction) > 100:
            raise ValidationError("jurisdiction too long (max 100)")
        filings = self.list_unbound()
        jur_filings = [f for f in filings if f.get("jurisdiction") == jurisdiction]
        submitted = [f for f in jur_filings if f.get("submitted")]
        accepted = [f for f in jur_filings if f.get("accepted")]
        from datetime import datetime

        now = datetime.utcnow().isoformat()
        overdue = [f for f in jur_filings if not f.get("submitted") and f.get("due_date", "") < now]
        total_fees = sum(f.get("filing_fee", 0.0) for f in jur_filings)
        return {
            "jurisdiction": jurisdiction,
            "total_filings": len(jur_filings),
            "submitted": len(submitted),
            "accepted": len(accepted),
            "overdue": len(overdue),
            "compliance_rate": round(len(submitted) / max(len(jur_filings), 1) * 100, 1),
            "total_fees": round(total_fees, 2),
        }
