"""Output formatters for maintenance scheduling domain."""

import csv
import io
import json
from datetime import datetime


def format_maintenance(item: dict, verbose: bool = False) -> str:
    """Format a single maintenance record as a readable string."""
    item_id = item.get("id", "unknown")
    parts: list[str] = []
    parts.append(f"[{item_id[:8]}]")
    if item.get("maintenance_type"):
        parts.append(f"maintenance_type={item['maintenance_type']}")
    if item.get("priority"):
        parts.append(f"priority={item['priority']}")
    if item.get("scheduled_date"):
        parts.append(f"scheduled_date={item['scheduled_date']}")
    if verbose:
        if item.get("vehicle_id"):
            parts.append(f"vehicle_id={item['vehicle_id']}")
        if item.get("cost_estimate"):
            parts.append(f"cost_estimate={item['cost_estimate']}")
        if item.get("technician"):
            parts.append(f"technician={item['technician']}")
    return " | ".join(parts)


def format_maintenance_table(items: list[dict], columns: list[str] | None = None) -> str:
    """Format a list of maintenance records as an ASCII table."""
    if not items:
        return "No maintenance records found."
    if columns is None:
        columns = ["maintenance_type", "priority", "scheduled_date", "vehicle_id"]
    widths = {col: max(len(col), max(len(str(item.get(col, ""))) for item in items)) for col in columns}
    header = " | ".join(col.ljust(widths[col]) for col in columns)
    separator = "-+-".join("-" * widths[col] for col in columns)
    rows: list[str] = [header, separator]
    for item in items:
        row = " | ".join(str(item.get(col, "")).ljust(widths[col]) for col in columns)
        rows.append(row)
    return "\n".join(rows)


def format_maintenance_summary(items: list[dict]) -> str:
    """Generate a summary report of maintenance records."""
    if not items:
        return "No data available for summary."
    total = len(items)
    by_category: dict[str, int] = {}
    for item in items:
        cat = item.get("maintenance_type", "unknown")
        by_category[cat] = by_category.get(cat, 0) + 1
    lines_out: list[str] = []
    lines_out.append("=== Maintenance Records Summary ===")
    lines_out.append(f"Total records: {total}")
    lines_out.append("\nBy maintenance_type:")
    for cat, count in sorted(by_category.items()):
        pct = (count / total) * 100 if total else 0
        lines_out.append(f"  {cat}: {count} ({pct:.1f}%)")
    numeric_values = [
        item.get("cost_estimate", 0) for item in items if isinstance(item.get("cost_estimate", 0), (int, float))
    ]
    if numeric_values:
        lines_out.append("\ncost_estimate statistics:")
        lines_out.append(f"  Min: {min(numeric_values):.2f}")
        lines_out.append(f"  Max: {max(numeric_values):.2f}")
        lines_out.append(f"  Avg: {sum(numeric_values) / len(numeric_values):.2f}")
    return "\n".join(lines_out)


def maintenance_to_csv(items: list[dict], fields_list: list[str] | None = None) -> str:
    """Export maintenance records to CSV format."""
    if not items:
        return ""
    if fields_list is None:
        fields_list = list(items[0].keys())
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=fields_list, extrasaction="ignore")
    writer.writeheader()
    for item in items:
        writer.writerow(item)
    return output.getvalue()


def maintenance_to_json_report(items: list[dict], include_meta: bool = True) -> str:
    """Export maintenance records as a JSON report with optional metadata."""
    report: dict = {}
    if include_meta:
        report["generated_at"] = datetime.utcnow().isoformat()
        report["total_count"] = len(items)
    report["data"] = items
    return json.dumps(report, indent=2, default=str)


def format_maintenance_compact(item: dict) -> str:
    """Single-line compact format for maintenance."""
    item_id = item.get("id", "?")[:8]
    primary = item.get("maintenance_type", "?")
    status = item.get("maintenance_status", "?")
    return f"{item_id} {primary} [{status}]"


def format_maintenance_diff(old: dict, new: dict) -> str:
    """Show differences between two versions of a maintenance record."""
    changes: list[str] = []
    all_keys = set(old.keys()) | set(new.keys())
    for key in sorted(all_keys):
        old_val = old.get(key)
        new_val = new.get(key)
        if old_val != new_val:
            changes.append(f"  {key}: {old_val} -> {new_val}")
    if not changes:
        return "No changes detected."
    return "Changes:\n" + "\n".join(changes)


def format_status_badge(status: str) -> str:
    """Return a text badge for the given status."""
    badges = {
        "active": "[ACTIVE]",
        "inactive": "[INACTIVE]",
        "pending": "[PENDING]",
        "completed": "[DONE]",
        "error": "[ERROR]",
    }
    return badges.get(status.lower(), f"[{status.upper()}]")
