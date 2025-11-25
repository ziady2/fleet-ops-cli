"""Manager for performance records operations."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError


class PerformanceMetricsManager(BaseManager):
    """Manage performance records."""

    COLLECTION_NAME = "performance_records"

    def _validate_data(self, data: dict) -> None:
        """Validate input data before creation."""
        required = {"entity_id", "entity_type", "metric_name", "metric_value"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("entity_type", "")) > 50:
            raise ValidationError("entity_type too long (max 50)")
        if len(data.get("metric_name", "")) > 100:
            raise ValidationError("metric_name too long (max 100)")
        if len(data.get("rating", "")) > 20:
            raise ValidationError("rating too long (max 20)")
        if len(data.get("calculated_by", "")) > 200:
            raise ValidationError("calculated_by too long (max 200)")
        if len(data.get("methodology", "")) > 200:
            raise ValidationError("methodology too long (max 200)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        """Return fields allowed in update()."""
        return {
            "benchmark",
            "calculated_by",
            "entity_id",
            "entity_type",
            "methodology",
            "metric_name",
            "metric_value",
            "notes",
            "period_end",
            "period_start",
            "rating",
            "tags",
        }

    def get_by_entity(self, entity_id: str) -> list[dict]:
        """Get records by entity_id."""
        items = self.list_unbound()
        return [i for i in items if i.get("entity_id") == entity_id]

    def get_by_metric(self, metric_name: str) -> list[dict]:
        """Get records by metric_name."""
        items = self.list_unbound()
        return [i for i in items if i.get("metric_name") == metric_name]

    def get_top_performers(self, metric_name: str, limit: int = 10) -> list[dict]:
        """Get top performing entities for a given metric."""
        items = self.list_unbound()
        filtered = [i for i in items if i.get("metric_name") == metric_name]
        sorted_items = sorted(
            filtered,
            key=lambda r: r.get("metric_value", 0),
            reverse=True,
        )
        return sorted_items[:limit]

    def update_rating(self, record_id: str, rating: str) -> dict:
        """Update the rating for a performance record."""
        from .utils import current_timestamp

        if len(rating) > 20:
            raise ValidationError("rating too long (max 20)")
        with self._guarded_write("update_rating", record_id) as items:
            record = next((r for r in items if r["id"] == record_id), None)
            if not record:
                raise NotFoundError(f"Performance record {record_id} not found")
            record["rating"] = rating
            record["updated_at"] = current_timestamp()
        self._audit("update_rating", record_id, {"rating": rating})
        return record

    def record_benchmark(self, record_id: str, benchmark: float) -> dict:
        """Set a benchmark value for comparison."""
        from .utils import current_timestamp

        with self._guarded_write("record_benchmark", record_id) as items:
            record = next((r for r in items if r["id"] == record_id), None)
            if not record:
                raise NotFoundError(f"Performance record {record_id} not found")
            record["benchmark"] = benchmark
            record["updated_at"] = current_timestamp()
        self._audit("record_benchmark", record_id, {"benchmark": benchmark})
        return record

    def archive_record(self, record_id: str, reason: str = "") -> dict:
        """Archive a record by marking it as archived."""
        if len(reason) > 500:
            raise ValidationError("reason too long (max 500)")
        from .utils import current_timestamp

        with self._guarded_write("archive", record_id) as items:
            record = next((r for r in items if r["id"] == record_id), None)
            if not record:
                raise NotFoundError(f"Record {record_id} not found")
            record["archived"] = True
            record["archived_at"] = current_timestamp()
            record["archive_reason"] = reason
            record["updated_at"] = current_timestamp()
        self._audit("archive", record_id, {"reason": reason})
        return record

    def restore_record(self, record_id: str) -> dict:
        """Restore a previously archived record."""
        from .utils import current_timestamp

        with self._guarded_write("restore", record_id) as items:
            record = next((r for r in items if r["id"] == record_id), None)
            if not record:
                raise NotFoundError(f"Record {record_id} not found")
            if not record.get("archived"):
                raise ValidationError(f"Record {record_id} is not archived")
            record["archived"] = False
            record.pop("archived_at", None)
            record.pop("archive_reason", None)
            record["updated_at"] = current_timestamp()
        self._audit("restore", record_id, {})
        return record

    def get_active_records(self) -> list[dict]:
        """Get all non-archived records."""
        items = self.list_unbound()
        return [r for r in items if not r.get("archived", False)]

    def get_archived_records(self) -> list[dict]:
        """Get all archived records."""
        items = self.list_unbound()
        return [r for r in items if r.get("archived", False)]

    def add_note(self, record_id: str, note_text: str, author: str = "") -> dict:
        """Add a note to a record."""
        if len(note_text) > 500:
            raise ValidationError("note_text too long (max 500)")
        if len(author) > 100:
            raise ValidationError("author too long (max 100)")
        from .utils import current_timestamp

        with self._guarded_write("add_note", record_id) as items:
            record = next((r for r in items if r["id"] == record_id), None)
            if not record:
                raise NotFoundError(f"Record {record_id} not found")
            notes = record.get("notes_list", [])
            notes.append({"text": note_text, "author": author, "created_at": current_timestamp()})
            record["notes_list"] = notes
            record["updated_at"] = current_timestamp()
        self._audit("add_note", record_id, {"author": author})
        return record

    def add_tag(self, record_id: str, tag: str) -> dict:
        """Add a tag to a record."""
        if len(tag) > 50:
            raise ValidationError("tag too long (max 50)")
        from .utils import current_timestamp

        with self._guarded_write("add_tag", record_id) as items:
            record = next((r for r in items if r["id"] == record_id), None)
            if not record:
                raise NotFoundError(f"Record {record_id} not found")
            tags = record.get("tags", [])
            if tag not in tags:
                tags.append(tag)
            record["tags"] = tags
            record["updated_at"] = current_timestamp()
        self._audit("add_tag", record_id, {"tag": tag})
        return record

    def remove_tag(self, record_id: str, tag: str) -> dict:
        """Remove a tag from a record."""
        from .utils import current_timestamp

        with self._guarded_write("remove_tag", record_id) as items:
            record = next((r for r in items if r["id"] == record_id), None)
            if not record:
                raise NotFoundError(f"Record {record_id} not found")
            tags = record.get("tags", [])
            if tag not in tags:
                raise NotFoundError(f"Tag '{tag}' not found on record")
            tags.remove(tag)
            record["tags"] = tags
            record["updated_at"] = current_timestamp()
        self._audit("remove_tag", record_id, {"tag": tag})
        return record

    def get_by_tag(self, tag: str) -> list[dict]:
        """Get records that have a specific tag."""
        items = self.list_unbound()
        return [r for r in items if tag in r.get("tags", [])]

    def search_records(self, query: str, fields: list[str] | None = None) -> list[dict]:
        """Search records by text query across specified fields."""
        if len(query) > 200:
            raise ValidationError("query too long (max 200)")
        items = self.list_unbound()
        q = query.lower()
        search_fields = fields or ["notes", "tags"]
        results: list[dict] = []
        for item in items:
            for field in search_fields:
                val = item.get(field, "")
                if isinstance(val, list):
                    if any(q in str(v).lower() for v in val):
                        results.append(item)
                        break
                elif q in str(val).lower():
                    results.append(item)
                    break
        return results

    def get_summary(self) -> dict:
        """Get summary statistics for all records."""
        items = self.list_unbound()
        active = [r for r in items if not r.get("archived", False)]
        archived = [r for r in items if r.get("archived", False)]
        all_tags: dict[str, int] = {}
        for item in items:
            for tag in item.get("tags", []):
                all_tags[tag] = all_tags.get(tag, 0) + 1
        return {
            "total_records": len(items),
            "active_records": len(active),
            "archived_records": len(archived),
            "top_tags": dict(sorted(all_tags.items(), key=lambda x: x[1], reverse=True)[:10]),
        }

    def bulk_archive(self, record_ids: list[str], reason: str = "") -> dict:
        """Archive multiple records at once."""
        if len(reason) > 500:
            raise ValidationError("reason too long (max 500)")
        archived: list[str] = []
        errors: list[dict] = []
        for rid in record_ids:
            try:
                self.archive_record(rid, reason)
                archived.append(rid)
            except (NotFoundError, ValidationError) as exc:
                errors.append({"id": rid, "error": str(exc)})
        return {"archived": archived, "errors": errors}

    def set_priority(self, record_id: str, priority: str) -> dict:
        """Set the priority level for a record."""
        valid_priorities = ("low", "medium", "high", "critical")
        if priority not in valid_priorities:
            raise ValidationError(f"Invalid priority: {priority}. Valid: {valid_priorities}")
        from .utils import current_timestamp

        with self._guarded_write("set_priority", record_id) as items:
            record = next((r for r in items if r["id"] == record_id), None)
            if not record:
                raise NotFoundError(f"Record {record_id} not found")
            record["priority"] = priority
            record["updated_at"] = current_timestamp()
        self._audit("set_priority", record_id, {"priority": priority})
        return record

    def get_by_priority(self, priority: str) -> list[dict]:
        """Get records filtered by priority level."""
        items = self.list_unbound()
        return [r for r in items if r.get("priority") == priority]

    def get_high_priority(self) -> list[dict]:
        """Get records with high or critical priority."""
        items = self.list_unbound()
        return [r for r in items if r.get("priority") in ("high", "critical")]

    def count_by_field(self, field: str) -> dict[str, int]:
        """Count records grouped by a field value."""
        items = self.list_unbound()
        counts: dict[str, int] = {}
        for item in items:
            val = str(item.get(field, "unknown"))
            counts[val] = counts.get(val, 0) + 1
        return counts

    def get_recent(self, limit: int = 20) -> list[dict]:
        """Get the most recently created records."""
        items = self.list_unbound()
        sorted_items = sorted(items, key=lambda x: x.get("created_at", ""), reverse=True)
        return sorted_items[:limit]

    def get_modified_since(self, since_date: str) -> list[dict]:
        """Get records modified after the given date."""
        items = self.list_unbound()
        return [r for r in items if r.get("updated_at", "") >= since_date]
