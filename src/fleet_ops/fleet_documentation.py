"""Fleet document management and version control."""

from datetime import datetime, timedelta

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetDocumentationManager(BaseManager):
    """Fleet document management and version control."""

    COLLECTION_NAME = "fleet_documents"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"document_name", "document_type", "owner_id"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("document_name", "")) > 300:
            raise ValidationError("document_name too long (max 300)")
        if len(data.get("document_type", "")) > 100:
            raise ValidationError("document_type too long (max 100)")
        if len(data.get("owner_id", "")) > 100:
            raise ValidationError("owner_id too long (max 100)")
        if len(data.get("description", "")) > 2000:
            raise ValidationError("description too long (max 2000)")

    def _allowed_fields(self) -> set:
        return {
            "approved",
            "category",
            "checksum",
            "confidential",
            "description",
            "document_name",
            "document_type",
            "driver_id",
            "expiration_date",
            "file_format",
            "file_size_bytes",
            "notes",
            "owner_id",
            "retention_years",
            "review_date",
            "reviewer_name",
            "subcategory",
            "tags",
            "vehicle_id",
            "version",
        }

    def document_inventory(self) -> dict:
        """Generate a full document inventory report."""
        items = self.list_unbound()
        by_type: dict[str, int] = {}
        by_category: dict[str, int] = {}
        by_format: dict[str, int] = {}
        total_size = 0
        confidential_count = 0
        for item in items:
            dtype = item.get("document_type", "unknown")
            cat = item.get("category", "uncategorized")
            fmt = item.get("file_format", "unknown")
            by_type[dtype] = by_type.get(dtype, 0) + 1
            by_category[cat] = by_category.get(cat, 0) + 1
            by_format[fmt] = by_format.get(fmt, 0) + 1
            total_size += int(item.get("file_size_bytes", 0))
            if item.get("confidential"):
                confidential_count += 1
        return {
            "total_documents": len(items),
            "total_size_mb": round(total_size / (1024 * 1024), 2),
            "by_type": by_type,
            "by_category": by_category,
            "by_format": by_format,
            "confidential_documents": confidential_count,
        }

    def expiring_documents(self, days_ahead: int = 30) -> list[dict]:
        """Find documents expiring within a time window."""
        items = self.list_unbound()
        cutoff = (datetime.utcnow() + timedelta(days=days_ahead)).isoformat()
        now = datetime.utcnow().isoformat()
        expiring: list[dict] = []
        for item in items:
            exp = item.get("expiration_date", "")
            if exp and now <= exp <= cutoff:
                days_left = max(
                    0,
                    (datetime.fromisoformat(exp) - datetime.utcnow()).days,
                )
                expiring.append(
                    {
                        "document_id": item["id"],
                        "document_name": item.get("document_name", ""),
                        "document_type": item.get("document_type", ""),
                        "expiration_date": exp,
                        "days_remaining": days_left,
                        "owner_id": item.get("owner_id", ""),
                    }
                )
        expiring.sort(key=lambda x: x["days_remaining"])
        return expiring

    def review_compliance(self) -> dict:
        """Analyze document review compliance status."""
        now = datetime.utcnow().isoformat()
        items = self.list_unbound()
        needs_review = 0
        reviewed = 0
        approved_count = 0
        overdue_review = 0
        for item in items:
            review_date = item.get("review_date", "")
            if review_date:
                if review_date < now:
                    overdue_review += 1
                reviewed += 1
            else:
                needs_review += 1
            if item.get("approved"):
                approved_count += 1
        total = len(items)
        return {
            "total_documents": total,
            "reviewed": reviewed,
            "needs_review": needs_review,
            "overdue_review": overdue_review,
            "approved": approved_count,
            "review_rate": (round(reviewed / total * 100, 1) if total > 0 else 0.0),
            "approval_rate": (round(approved_count / total * 100, 1) if total > 0 else 0.0),
        }

    def retention_analysis(self) -> dict:
        """Analyze document retention policies and disposal eligibility."""
        items = self.list_unbound()
        retention_groups: dict[int, int] = {}
        eligible_for_disposal = 0
        for item in items:
            years = int(item.get("retention_years", 0))
            if years > 0:
                retention_groups[years] = retention_groups.get(years, 0) + 1
                created = item.get("created_at", "")
                if created:
                    try:
                        age_years = (datetime.utcnow() - datetime.fromisoformat(created)).days / 365.25
                        if age_years >= years:
                            eligible_for_disposal += 1
                    except (ValueError, TypeError):
                        pass
        return {
            "retention_groups": dict(sorted(retention_groups.items())),
            "eligible_for_disposal": eligible_for_disposal,
            "total_with_retention": sum(retention_groups.values()),
        }

    def storage_utilization(self) -> dict:
        """Analyze storage usage by document type and owner."""
        items = self.list_unbound()
        by_owner: dict[str, int] = {}
        by_type: dict[str, int] = {}
        for item in items:
            size = int(item.get("file_size_bytes", 0))
            owner = item.get("owner_id", "unknown")
            dtype = item.get("document_type", "unknown")
            by_owner[owner] = by_owner.get(owner, 0) + size
            by_type[dtype] = by_type.get(dtype, 0) + size
        total_bytes = sum(by_owner.values())
        owner_pcts = {k: round(v / total_bytes * 100, 1) for k, v in by_owner.items()} if total_bytes > 0 else {}
        return {
            "total_storage_mb": round(total_bytes / (1024 * 1024), 2),
            "by_owner_mb": {
                k: round(v / (1024 * 1024), 2)
                for k, v in sorted(
                    by_owner.items(),
                    key=lambda x: x[1],
                    reverse=True,
                )
            },
            "by_type_mb": {
                k: round(v / (1024 * 1024), 2)
                for k, v in sorted(
                    by_type.items(),
                    key=lambda x: x[1],
                    reverse=True,
                )
            },
            "owner_percentages": owner_pcts,
        }

    def approve_document(self, document_id: str, reviewer_name: str) -> dict:
        """Approve a document after review."""
        if not reviewer_name or len(reviewer_name) > 200:
            raise ValidationError("Reviewer name required (max 200 chars)")
        with self._guarded_write("approve_document", document_id) as items:
            item = next(
                (i for i in items if i["id"] == document_id),
                None,
            )
            if not item:
                raise NotFoundError(f"Document {document_id} not found")
            item["approved"] = True
            item["reviewer_name"] = reviewer_name
            item["review_date"] = current_timestamp()
            item["updated_at"] = current_timestamp()
        self._audit(
            "approve_document",
            document_id,
            {"reviewer_name": reviewer_name},
        )
        return item
