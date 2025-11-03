"""Fleet tax reporting and compliance."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetTaxReportingManager(BaseManager):
    """Fleet tax reporting and filing management."""

    COLLECTION_NAME = "fleet_tax_reporting"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"tax_year", "jurisdiction", "tax_type"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("tax_year", "")) > 10:
            raise ValidationError("tax_year too long (max 10)")
        if len(data.get("jurisdiction", "")) > 200:
            raise ValidationError("jurisdiction too long (max 200)")
        if len(data.get("tax_type", "")) > 100:
            raise ValidationError("tax_type too long (max 100)")

    def _allowed_fields(self) -> set:
        return {
            "assessment_value",
            "deductions",
            "due_date",
            "exemptions",
            "filing_status",
            "jurisdiction",
            "mileage_reported",
            "notes",
            "paid_amount",
            "penalties",
            "refund_amount",
            "tags",
            "tax_rate_pct",
            "tax_type",
            "tax_year",
            "taxable_amount",
            "total_tax_liability",
        }

    def tax_liability_summary(self) -> dict:
        """Summarize fleet tax liabilities."""
        items = self.list_unbound()
        total_liability = 0.0
        total_paid = 0.0
        total_penalties = 0.0
        by_type: dict[str, dict] = {}
        for item in items:
            liability = float(item.get("total_tax_liability", 0))
            paid = float(item.get("paid_amount", 0))
            penalties = float(item.get("penalties", 0))
            ttype = item.get("tax_type", "other")
            total_liability += liability
            total_paid += paid
            total_penalties += penalties
            if ttype not in by_type:
                by_type[ttype] = {
                    "liability": 0.0,
                    "paid": 0.0,
                    "count": 0,
                }
            by_type[ttype]["liability"] += liability
            by_type[ttype]["paid"] += paid
            by_type[ttype]["count"] += 1
        result: list[dict] = []
        for ttype, data in by_type.items():
            result.append(
                {
                    "tax_type": ttype,
                    "total_liability": round(data["liability"], 2),
                    "total_paid": round(data["paid"], 2),
                    "outstanding": round(data["liability"] - data["paid"], 2),
                    "filings": data["count"],
                }
            )
        return {
            "total_liability": round(total_liability, 2),
            "total_paid": round(total_paid, 2),
            "outstanding": round(total_liability - total_paid, 2),
            "total_penalties": round(total_penalties, 2),
            "by_tax_type": result,
        }

    def jurisdiction_analysis(self) -> dict:
        """Analyze taxes by jurisdiction."""
        items = self.list_unbound()
        by_jurisdiction: dict[str, dict] = {}
        for item in items:
            jur = item.get("jurisdiction", "unknown")
            liability = float(item.get("total_tax_liability", 0))
            rate = float(item.get("tax_rate_pct", 0))
            if jur not in by_jurisdiction:
                by_jurisdiction[jur] = {
                    "liability": 0.0,
                    "rates": [],
                    "filings": 0,
                }
            by_jurisdiction[jur]["liability"] += liability
            if rate > 0:
                by_jurisdiction[jur]["rates"].append(rate)
            by_jurisdiction[jur]["filings"] += 1
        result: list[dict] = []
        for jur, data in by_jurisdiction.items():
            avg_rate = round(sum(data["rates"]) / len(data["rates"]), 2) if data["rates"] else 0.0
            result.append(
                {
                    "jurisdiction": jur,
                    "total_liability": round(data["liability"], 2),
                    "avg_tax_rate_pct": avg_rate,
                    "filings": data["filings"],
                }
            )
        result.sort(key=lambda x: x["total_liability"], reverse=True)
        return {"jurisdictions": result}

    def deduction_report(self) -> dict:
        """Report on tax deductions and exemptions."""
        items = self.list_unbound()
        total_deductions = 0.0
        total_exemptions = 0.0
        total_refunds = 0.0
        entries: list[dict] = []
        for item in items:
            ded = float(item.get("deductions", 0))
            exempt = float(item.get("exemptions", 0))
            refund = float(item.get("refund_amount", 0))
            total_deductions += ded
            total_exemptions += exempt
            total_refunds += refund
            if ded > 0 or exempt > 0:
                entries.append(
                    {
                        "tax_year": item.get("tax_year", ""),
                        "jurisdiction": item.get("jurisdiction", ""),
                        "deductions": round(ded, 2),
                        "exemptions": round(exempt, 2),
                    }
                )
        return {
            "total_deductions": round(total_deductions, 2),
            "total_exemptions": round(total_exemptions, 2),
            "total_refunds": round(total_refunds, 2),
            "entries": entries[:10],
        }

    def filing_status_overview(self) -> dict:
        """Overview of tax filing statuses."""
        items = self.list_unbound()
        by_status: dict[str, int] = {}
        overdue: list[dict] = []
        now = current_timestamp()[:10]
        for item in items:
            filing = item.get("filing_status", "pending")
            by_status[filing] = by_status.get(filing, 0) + 1
            due_date = item.get("due_date", "")
            if filing == "pending" and due_date and due_date < now:
                overdue.append(
                    {
                        "tax_year": item.get("tax_year", ""),
                        "jurisdiction": item.get("jurisdiction", ""),
                        "due_date": due_date,
                    }
                )
        return {
            "by_filing_status": by_status,
            "overdue_count": len(overdue),
            "overdue_filings": overdue[:10],
        }

    def mark_filed(self, record_id: str, paid: float) -> dict:
        """Mark a tax record as filed and paid."""
        if paid < 0:
            raise ValidationError("Paid amount cannot be negative")
        with self._guarded_write("mark_filed", record_id) as items:
            item = next((i for i in items if i["id"] == record_id), None)
            if not item:
                raise NotFoundError(f"Tax record {record_id} not found")
            item["filing_status"] = "filed"
            item["paid_amount"] = paid
            item["updated_at"] = current_timestamp()
        self._audit(
            "mark_filed",
            record_id,
            {"paid_amount": paid},
        )
        return item
