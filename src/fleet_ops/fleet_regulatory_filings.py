"""Fleet regulatory filings and submissions."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetRegulatoryFilingsManager(BaseManager):
    """Fleet regulatory filing and submission management."""

    COLLECTION_NAME = "fleet_regulatory_filings"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"filing_type", "regulatory_body", "filing_period"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("filing_type", "")) > 200:
            raise ValidationError("filing_type too long (max 200)")
        if len(data.get("regulatory_body", "")) > 200:
            raise ValidationError("regulatory_body too long (max 200)")
        if len(data.get("filing_period", "")) > 50:
            raise ValidationError("filing_period too long (max 50)")

    def _allowed_fields(self) -> set:
        return {
            "attachment_count",
            "deadline",
            "filing_fee",
            "filing_period",
            "filing_reference",
            "filing_type",
            "notes",
            "penalties_incurred",
            "regulatory_body",
            "responsible_person",
            "submission_date",
            "submission_status",
            "tags",
            "vehicles_covered",
        }

    def filing_overview(self) -> dict:
        """Overview of regulatory filings."""
        items = self.list_unbound()
        by_body: dict[str, dict] = {}
        total_fees = 0.0
        total_penalties = 0.0
        for item in items:
            body = item.get("regulatory_body", "unknown")
            fee = float(item.get("filing_fee", 0))
            penalty = float(item.get("penalties_incurred", 0))
            filing_status = item.get("submission_status", "pending")
            total_fees += fee
            total_penalties += penalty
            if body not in by_body:
                by_body[body] = {"filings": 0, "submitted": 0, "pending": 0}
            by_body[body]["filings"] += 1
            if filing_status == "submitted":
                by_body[body]["submitted"] += 1
            elif filing_status == "pending":
                by_body[body]["pending"] += 1
        result: list[dict] = []
        for body, data in by_body.items():
            result.append(
                {
                    "regulatory_body": body,
                    "total_filings": data["filings"],
                    "submitted": data["submitted"],
                    "pending": data["pending"],
                }
            )
        return {
            "total_filings": len(items),
            "total_fees": round(total_fees, 2),
            "total_penalties": round(total_penalties, 2),
            "by_regulatory_body": result,
        }

    def deadline_tracking(self) -> dict:
        """Track filing deadlines."""
        items = self.list_unbound()
        now = current_timestamp()[:10]
        overdue: list[dict] = []
        upcoming: list[dict] = []
        for item in items:
            deadline = item.get("deadline", "")
            submission_status = item.get("submission_status", "pending")
            if deadline and submission_status == "pending":
                entry = {
                    "filing_type": item.get("filing_type", ""),
                    "regulatory_body": item.get("regulatory_body", ""),
                    "deadline": deadline,
                }
                if deadline < now:
                    overdue.append(entry)
                else:
                    upcoming.append(entry)
        upcoming.sort(key=lambda x: x["deadline"])
        overdue.sort(key=lambda x: x["deadline"])
        return {
            "overdue_count": len(overdue),
            "upcoming_count": len(upcoming),
            "overdue": overdue[:10],
            "upcoming": upcoming[:10],
        }

    def compliance_rate(self) -> dict:
        """Calculate filing compliance rates."""
        items = self.list_unbound()
        on_time = 0
        late = 0
        for item in items:
            deadline = item.get("deadline", "")
            submitted = item.get("submission_date", "")
            if deadline and submitted:
                if submitted <= deadline:
                    on_time += 1
                else:
                    late += 1
        total = on_time + late
        return {
            "on_time": on_time,
            "late": late,
            "compliance_rate_pct": (round(on_time / total * 100, 1) if total > 0 else 0.0),
        }

    def cost_analysis(self) -> dict:
        """Analyze regulatory filing costs."""
        items = self.list_unbound()
        by_type: dict[str, float] = {}
        for item in items:
            ftype = item.get("filing_type", "other")
            fee = float(item.get("filing_fee", 0))
            by_type[ftype] = by_type.get(ftype, 0) + fee
        result: list[dict] = []
        for ftype, total_fee in by_type.items():
            result.append({"filing_type": ftype, "total_fees": round(total_fee, 2)})
        result.sort(key=lambda x: x["total_fees"], reverse=True)
        return {"cost_by_type": result}

    def submit_filing(self, filing_id: str) -> dict:
        """Mark a filing as submitted."""
        with self._guarded_write("submit_filing", filing_id) as items:
            item = next((i for i in items if i["id"] == filing_id), None)
            if not item:
                raise NotFoundError(f"Filing {filing_id} not found")
            item["submission_status"] = "submitted"
            item["submission_date"] = current_timestamp()[:10]
            item["updated_at"] = current_timestamp()
        self._audit("submit_filing", filing_id, {})
        return item
