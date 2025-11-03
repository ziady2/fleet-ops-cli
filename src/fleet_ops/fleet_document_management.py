"""Fleet domain module: FleetDocumentManagementManager."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetDocumentManagementManager(BaseManager):
    """Manager for fleet documents operations."""

    COLLECTION_NAME = "fleet_documents"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"document_type", "entity_id", "entity_type", "file_name"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("document_type", "")) > 100:
            raise ValidationError("document_type too long (max 100)")
        if len(data.get("entity_id", "")) > 50:
            raise ValidationError("entity_id too long (max 50)")
        if len(data.get("entity_type", "")) > 50:
            raise ValidationError("entity_type too long (max 50)")
        if len(data.get("file_name", "")) > 255:
            raise ValidationError("file_name too long (max 255)")
        if len(data.get("mime_type", "")) > 100:
            raise ValidationError("mime_type too long (max 100)")
        if len(data.get("issuing_authority", "")) > 200:
            raise ValidationError("issuing_authority too long (max 200)")
        if len(data.get("storage_path", "")) > 500:
            raise ValidationError("storage_path too long (max 500)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        return {
            "checksum",
            "document_type",
            "entity_id",
            "entity_type",
            "expiry_date",
            "file_name",
            "file_size_bytes",
            "issued_date",
            "issuing_authority",
            "mime_type",
            "notes",
            "storage_path",
            "tags",
            "version",
        }

    def mark_expired(self, document_id: str, reason: str) -> dict:
        if len(reason) > 500:
            raise ValidationError("Reason too long (max 500)")
        with self._guarded_write("mark_expired", document_id) as items:
            item = next((i for i in items if i["id"] == document_id), None)
            if not item:
                raise NotFoundError(f"FleetDocumentManagementManager item {document_id} not found")
            item["expired"] = True
            item["expired_at"] = current_timestamp()
            item["expiry_reason"] = reason
            item["updated_at"] = current_timestamp()
        self._audit("mark_expired", document_id, {"reason": reason})
        return item

    def get_documents_by_entity(self, entity_id: str) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if i.get("entity_id") == entity_id]

    def get_expired_documents(self) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if i.get("expired")]

    def get_documents_by_type(self, document_type: str) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if i.get("document_type") == document_type]

    def calculate_total_storage_bytes(self) -> int:
        items = self.list_unbound()
        return sum(i.get("file_size_bytes", 0) for i in items if isinstance(i.get("file_size_bytes"), (int, float)))
