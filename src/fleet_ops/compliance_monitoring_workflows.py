"""Business workflows for compliance monitoring domain."""

from .compliance_monitoring import ComplianceMonitoringManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp


def batch_create_compliance_records(manager: ComplianceMonitoringManager, items_data: list[dict]) -> dict:
    """Create multiple compliance records in a batch, returning results and errors."""
    created: list[dict] = []
    errors: list[dict] = []
    for i, data in enumerate(items_data):
        try:
            item = manager.create(data)
            created.append(item)
        except (ValidationError, ValueError) as exc:
            errors.append({"index": i, "error": str(exc), "data": data})
    return {"created": created, "errors": errors, "total": len(items_data)}


def archive_compliance_record(manager: ComplianceMonitoringManager, item_id: str, reason: str = "") -> dict:
    """Archive a compliance_record by marking it as archived."""
    item = manager.get(item_id)
    if not item:
        raise NotFoundError(f"Compliance_Record {item_id} not found")
    with manager._guarded_write("archive", item_id) as items:
        target = next((i for i in items if i["id"] == item_id), None)
        if not target:
            raise NotFoundError(f"Compliance_Record {item_id} not found")
        target["archived"] = True
        target["archived_at"] = current_timestamp()
        target["archive_reason"] = reason
        target["updated_at"] = current_timestamp()
    manager._audit("archive", item_id, {"reason": reason})
    return target


def restore_compliance_record(manager: ComplianceMonitoringManager, item_id: str) -> dict:
    """Restore a previously archived compliance_record."""
    with manager._guarded_write("restore", item_id) as items:
        target = next((i for i in items if i["id"] == item_id), None)
        if not target:
            raise NotFoundError(f"Compliance_Record {item_id} not found")
        if not target.get("archived"):
            raise ValidationError(f"Compliance_Record {item_id} is not archived")
        target["archived"] = False
        target.pop("archived_at", None)
        target.pop("archive_reason", None)
        target["updated_at"] = current_timestamp()
    manager._audit("restore", item_id, {})
    return target


def bulk_update_compliance_records(manager: ComplianceMonitoringManager, updates: list[dict]) -> dict:
    """Apply updates to multiple compliance records."""
    updated: list[dict] = []
    errors: list[dict] = []
    for entry in updates:
        item_id = entry.get("id", "")
        data = entry.get("data", {})
        try:
            result = manager.update(item_id, data)
            updated.append(result)
        except (KeyError, ValueError, ValidationError) as exc:
            errors.append({"id": item_id, "error": str(exc)})
    return {"updated": updated, "errors": errors}


def search_compliance_records(manager: ComplianceMonitoringManager, filters: dict) -> list[dict]:
    """Search compliance records by multiple filter criteria."""
    items = manager.list_unbound()
    results = items
    for field, value in filters.items():
        if isinstance(value, str):
            results = [i for i in results if value.lower() in str(i.get(field, "")).lower()]
        elif isinstance(value, (int, float)):
            results = [i for i in results if i.get(field) == value]
        elif isinstance(value, list):
            results = [i for i in results if i.get(field) in value]
    return results


def find_duplicate_compliance_records(manager: ComplianceMonitoringManager, field: str) -> list[list[dict]]:
    """Find groups of compliance records with duplicate values in the given field."""
    items = manager.list_unbound()
    by_value: dict[str, list[dict]] = {}
    for item in items:
        val = str(item.get(field, ""))
        if val:
            by_value.setdefault(val, []).append(item)
    return [group for group in by_value.values() if len(group) > 1]


def export_compliance_records_report(manager: ComplianceMonitoringManager, format_type: str = "json") -> str:
    """Export all compliance records as a formatted report."""
    import json as json_mod

    items = manager.list_unbound()
    if format_type == "json":
        return json_mod.dumps(items, indent=2, default=str)
    elif format_type == "summary":
        lines_out = [f"Total compliance records: {len(items)}"]
        for item in items[:20]:
            lines_out.append(f"  - {item.get('id', '?')[:8]}: {item.get('compliance_status', '?')}")
        if len(items) > 20:
            lines_out.append(f"  ... and {len(items) - 20} more")
        return "\n".join(lines_out)
    raise ValidationError(f"Unknown format: {format_type}")


def cleanup_old_compliance_records(manager: ComplianceMonitoringManager, before_date: str) -> dict:
    """Delete compliance records older than the given date."""
    items = manager.list_unbound()
    to_delete: list[str] = []
    for item in items:
        item_date = item.get("expiry_date", "")
        if item_date and item_date < before_date:
            to_delete.append(item["id"])
    deleted = 0
    errors: list[str] = []
    for item_id in to_delete:
        try:
            manager.delete(item_id)
            deleted += 1
        except KeyError:
            errors.append(item_id)
    return {"deleted": deleted, "errors": errors, "total_checked": len(items)}
