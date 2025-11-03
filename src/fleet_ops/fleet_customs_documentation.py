"""Fleet customs documentation management."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetCustomsDocumentationManager(BaseManager):
    """Fleet customs paperwork and trade documentation."""

    COLLECTION_NAME = "fleet_customs_documentation"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"document_id", "document_type", "shipment_ref"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("document_id", "")) > 100:
            raise ValidationError("document_id too long (max 100)")
        if len(data.get("document_type", "")) > 100:
            raise ValidationError("document_type too long (max 100)")
        if len(data.get("shipment_ref", "")) > 100:
            raise ValidationError("shipment_ref too long (max 100)")

    def _allowed_fields(self) -> set:
        return {
            "broker_id",
            "country_of_origin",
            "customs_value",
            "destination_country",
            "document_id",
            "document_type",
            "duty_paid",
            "duty_rate_pct",
            "filing_date",
            "hs_code",
            "notes",
            "processing_fee",
            "shipment_ref",
            "submission_status",
            "tags",
            "tariff_classification",
        }

    def documentation_overview(self) -> dict:
        """Overview of customs documentation status."""
        items = self.list_unbound()
        by_status: dict[str, int] = {}
        by_type: dict[str, int] = {}
        total_value = 0.0
        total_duty = 0.0
        for item in items:
            doc_status = item.get("submission_status", "pending")
            doc_type = item.get("document_type", "unknown")
            value = float(item.get("customs_value", 0))
            duty = float(item.get("duty_paid", 0))
            by_status[doc_status] = by_status.get(doc_status, 0) + 1
            by_type[doc_type] = by_type.get(doc_type, 0) + 1
            total_value += value
            total_duty += duty
        return {
            "total_documents": len(items),
            "total_customs_value": round(total_value, 2),
            "total_duty_paid": round(total_duty, 2),
            "by_status": by_status,
            "by_type": by_type,
        }

    def duty_analysis(self) -> dict:
        """Analyze duty payments and rates."""
        items = self.list_unbound()
        by_country: dict[str, dict] = {}
        for item in items:
            country = item.get("destination_country", "unknown")
            duty = float(item.get("duty_paid", 0))
            rate = float(item.get("duty_rate_pct", 0))
            if country not in by_country:
                by_country[country] = {"duty": 0.0, "rates": [], "count": 0}
            by_country[country]["duty"] += duty
            if rate > 0:
                by_country[country]["rates"].append(rate)
            by_country[country]["count"] += 1
        result: list[dict] = []
        for country, data in by_country.items():
            avg_rate = round(sum(data["rates"]) / len(data["rates"]), 2) if data["rates"] else 0.0
            result.append(
                {
                    "country": country,
                    "total_duty": round(data["duty"], 2),
                    "avg_rate_pct": avg_rate,
                    "documents": data["count"],
                }
            )
        result.sort(key=lambda x: x["total_duty"], reverse=True)
        return {"duty_by_country": result}

    def tariff_classification_report(self) -> dict:
        """Report on tariff classifications used."""
        items = self.list_unbound()
        by_hs: dict[str, dict] = {}
        for item in items:
            hs = item.get("hs_code", "unclassified")
            value = float(item.get("customs_value", 0))
            if hs not in by_hs:
                by_hs[hs] = {"count": 0, "value": 0.0}
            by_hs[hs]["count"] += 1
            by_hs[hs]["value"] += value
        result: list[dict] = []
        for hs, data in by_hs.items():
            result.append(
                {
                    "hs_code": hs,
                    "shipments": data["count"],
                    "total_value": round(data["value"], 2),
                }
            )
        result.sort(key=lambda x: x["total_value"], reverse=True)
        return {"by_hs_code": result}

    def broker_performance(self) -> dict:
        """Analyze customs broker performance."""
        items = self.list_unbound()
        by_broker: dict[str, dict] = {}
        for item in items:
            broker = item.get("broker_id", "unknown")
            fee = float(item.get("processing_fee", 0))
            if broker not in by_broker:
                by_broker[broker] = {"docs": 0, "fees": 0.0}
            by_broker[broker]["docs"] += 1
            by_broker[broker]["fees"] += fee
        result: list[dict] = []
        for broker, data in by_broker.items():
            avg_fee = round(data["fees"] / data["docs"], 2) if data["docs"] > 0 else 0.0
            result.append(
                {
                    "broker_id": broker,
                    "documents": data["docs"],
                    "total_fees": round(data["fees"], 2),
                    "avg_fee": avg_fee,
                }
            )
        result.sort(key=lambda x: x["avg_fee"])
        return {"broker_comparison": result}

    def approve_submission(self, doc_id: str) -> dict:
        """Approve a customs document submission."""
        with self._guarded_write("approve_submission", doc_id) as items:
            item = next((i for i in items if i["id"] == doc_id), None)
            if not item:
                raise NotFoundError(f"Document {doc_id} not found")
            item["submission_status"] = "approved"
            item["updated_at"] = current_timestamp()
        self._audit("approve_submission", doc_id, {})
        return item
