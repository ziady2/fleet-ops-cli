"""Fleet operations document management module."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .validators import sanitize_text


class DocumentManager(BaseManager):
    """Manager for documents operations."""

    COLLECTION_NAME = "documents"

    def _validate_data(self, data: dict) -> None:
        """Validate required fields and string lengths."""
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"document_type", "owner_id", "title"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("title", "")) > 300:
            raise ValidationError("title too long (max 300)")
        if len(data.get("document_number", "")) > 100:
            raise ValidationError("document_number too long (max 100)")
        if len(data.get("issuing_authority", "")) > 200:
            raise ValidationError("issuing_authority too long (max 200)")
        if len(data.get("file_path", "")) > 500:
            raise ValidationError("file_path too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        """Fields allowed in update operations."""
        return {
            "document_number",
            "document_type",
            "driver_id",
            "expiry_date",
            "file_path",
            "issued_date",
            "issuing_authority",
            "notes",
            "owner_id",
            "tags",
            "title",
            "vehicle_id",
            "version",
        }

    def get_expiring_documents(self, within_days: int = 30) -> list[dict]:
        """Find documents expiring within a given number of days."""
        import datetime

        items = self.list_unbound()
        now = datetime.datetime.now(datetime.timezone.utc)
        threshold = now + datetime.timedelta(days=within_days)
        expiring = []
        for doc in items:
            expiry = doc.get("expiry_date", "")
            if not expiry:
                continue
            try:
                exp_dt = datetime.datetime.fromisoformat(expiry.replace("Z", "+00:00"))
                if now <= exp_dt <= threshold:
                    expiring.append(
                        {
                            "document_id": doc["id"],
                            "title": doc.get("title"),
                            "type": doc.get("document_type"),
                            "expiry_date": expiry,
                            "days_until_expiry": (exp_dt - now).days,
                            "owner_id": doc.get("owner_id"),
                            "vehicle_id": doc.get("vehicle_id"),
                            "driver_id": doc.get("driver_id"),
                        }
                    )
            except (ValueError, TypeError):
                pass
        return sorted(expiring, key=lambda x: x["days_until_expiry"])

    def get_expired_documents(self) -> list[dict]:
        """Find all currently expired documents."""
        import datetime

        items = self.list_unbound()
        now = datetime.datetime.now(datetime.timezone.utc)
        expired = []
        for doc in items:
            expiry = doc.get("expiry_date", "")
            if not expiry:
                continue
            try:
                exp_dt = datetime.datetime.fromisoformat(expiry.replace("Z", "+00:00"))
                if exp_dt < now:
                    expired.append(
                        {
                            "document_id": doc["id"],
                            "title": doc.get("title"),
                            "type": doc.get("document_type"),
                            "expiry_date": expiry,
                            "days_expired": (now - exp_dt).days,
                            "owner_id": doc.get("owner_id"),
                        }
                    )
            except (ValueError, TypeError):
                pass
        return sorted(expired, key=lambda x: x["days_expired"], reverse=True)

    def renew_document(self, doc_id: str, new_expiry: str, new_number: str = "") -> dict:
        """Renew a document with a new expiry date and optional new number."""
        if len(new_expiry) > 50:
            raise ValidationError("new_expiry too long (max 50)")
        if new_number and len(new_number) > 100:
            raise ValidationError("new_number too long (max 100)")
        from .utils import current_timestamp

        with self._guarded_write("renew_document", doc_id) as items:
            doc = next((d for d in items if d["id"] == doc_id), None)
            if not doc:
                raise NotFoundError(f"Document {doc_id} not found")
            old_expiry = doc.get("expiry_date")
            doc["expiry_date"] = new_expiry
            if new_number:
                doc["document_number"] = new_number
            version = int(doc.get("version", 1)) + 1
            doc["version"] = version
            doc["renewal_count"] = int(doc.get("renewal_count", 0)) + 1
            doc["last_renewed_at"] = current_timestamp()
            doc["updated_at"] = current_timestamp()
        self._audit(
            "renew_document",
            doc_id,
            {
                "old_expiry": old_expiry,
                "new_expiry": new_expiry,
                "version": version,
            },
        )
        return doc

    def verify_compliance(self, entity_type: str, entity_id: str, required_types: list[str]) -> dict:
        """Check if an entity has all required document types and they are current."""
        if entity_type not in ("vehicle", "driver"):
            raise ValidationError("entity_type must be 'vehicle' or 'driver'")
        if len(entity_id) > 100:
            raise ValidationError("entity_id too long (max 100)")
        import datetime

        items = self.list_unbound()
        id_field = "vehicle_id" if entity_type == "vehicle" else "driver_id"
        entity_docs = [d for d in items if d.get(id_field) == entity_id]
        now = datetime.datetime.now(datetime.timezone.utc)
        results: list[dict] = []
        all_compliant = True
        for req_type in required_types:
            matching = [d for d in entity_docs if d.get("document_type") == req_type]
            if not matching:
                results.append({"type": req_type, "status": "missing", "compliant": False})
                all_compliant = False
                continue
            latest = max(matching, key=lambda d: d.get("expiry_date", ""))
            expiry = latest.get("expiry_date", "")
            try:
                exp_dt = datetime.datetime.fromisoformat(expiry.replace("Z", "+00:00"))
                expired = exp_dt < now
            except (ValueError, TypeError):
                expired = True
            if expired:
                results.append({"type": req_type, "status": "expired", "compliant": False, "doc_id": latest["id"]})
                all_compliant = False
            else:
                results.append({"type": req_type, "status": "current", "compliant": True, "doc_id": latest["id"]})
        return {
            "entity_type": entity_type,
            "entity_id": entity_id,
            "overall_compliant": all_compliant,
            "requirements": results,
        }

    def get_document_audit_history(self, doc_id: str) -> dict:
        """Get the full revision and renewal history of a document."""
        doc = self.get(doc_id)
        if not doc:
            raise NotFoundError(f"Document {doc_id} not found")
        audits = self.storage.load("audit_log")  # type: ignore[union-attr]  # audit_log is infrastructure, not domain
        doc_audits = [a for a in audits if a.get("item_id") == doc_id]
        return {
            "document_id": doc_id,
            "title": doc.get("title"),
            "current_version": doc.get("version", 1),
            "renewal_count": doc.get("renewal_count", 0),
            "audit_entries": doc_audits[-50:],
        }
