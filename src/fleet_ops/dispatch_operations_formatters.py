"""Output formatters for dispatch operations domain."""

import csv
import io
import json
from datetime import datetime


def format_dispatch(item: dict, verbose: bool = False) -> str:
    """Format a single dispatch record as a readable string."""
    item_id = item.get("id", "unknown")
    parts: list[str] = []
    parts.append(f"[{item_id[:8]}]")
    if item.get("destination"):
        parts.append(f"destination={item['destination']}")
    if item.get("driver_id"):
        parts.append(f"driver_id={item['driver_id']}")
    if item.get("order_number"):
        parts.append(f"order_number={item['order_number']}")
    if verbose:
        if item.get("vehicle_id"):
            parts.append(f"vehicle_id={item['vehicle_id']}")
        if item.get("order_id"):
            parts.append(f"order_id={item['order_id']}")
        if item.get("pickup_location"):
            parts.append(f"pickup_location={item['pickup_location']}")
        if item.get("delivery_location"):
            parts.append(f"delivery_location={item['delivery_location']}")
    return " | ".join(parts)


def format_dispatch_table(items: list[dict], columns: list[str] | None = None) -> str:
    """Format a list of dispatches as an ASCII table."""
    if not items:
        return "No dispatches found."
    if columns is None:
        columns = ["destination", "driver_id", "order_number", "vehicle_id"]
    widths = {col: max(len(col), max(len(str(item.get(col, ""))) for item in items)) for col in columns}
    header = " | ".join(col.ljust(widths[col]) for col in columns)
    separator = "-+-".join("-" * widths[col] for col in columns)
    rows: list[str] = [header, separator]
    for item in items:
        row = " | ".join(str(item.get(col, "")).ljust(widths[col]) for col in columns)
        rows.append(row)
    return "\n".join(rows)


def format_dispatch_summary(items: list[dict]) -> str:
    """Generate a summary report of dispatches."""
    if not items:
        return "No data available for summary."
    total = len(items)
    by_category: dict[str, int] = {}
    for item in items:
        cat = item.get("priority", "unknown")
        by_category[cat] = by_category.get(cat, 0) + 1
    lines_out: list[str] = []
    lines_out.append("=== Dispatches Summary ===")
    lines_out.append(f"Total records: {total}")
    lines_out.append("\nBy priority:")
    for cat, count in sorted(by_category.items()):
        pct = (count / total) * 100 if total else 0
        lines_out.append(f"  {cat}: {count} ({pct:.1f}%)")
    numeric_values = [
        item.get("estimated_duration_hours", 0)
        for item in items
        if isinstance(item.get("estimated_duration_hours", 0), (int, float))
    ]
    if numeric_values:
        lines_out.append("\nestimated_duration_hours statistics:")
        lines_out.append(f"  Min: {min(numeric_values):.2f}")
        lines_out.append(f"  Max: {max(numeric_values):.2f}")
        lines_out.append(f"  Avg: {sum(numeric_values) / len(numeric_values):.2f}")
    return "\n".join(lines_out)


def dispatch_to_csv(items: list[dict], fields_list: list[str] | None = None) -> str:
    """Export dispatches to CSV format."""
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


def dispatch_to_json_report(items: list[dict], include_meta: bool = True) -> str:
    """Export dispatches as a JSON report with optional metadata."""
    report: dict = {}
    if include_meta:
        report["generated_at"] = datetime.utcnow().isoformat()
        report["total_count"] = len(items)
    report["data"] = items
    return json.dumps(report, indent=2, default=str)


def format_dispatch_compact(item: dict) -> str:
    """Single-line compact format for dispatch."""
    item_id = item.get("id", "?")[:8]
    primary = item.get("destination", "?")
    status = item.get("dispatch_status", "?")
    return f"{item_id} {primary} [{status}]"


def format_dispatch_diff(old: dict, new: dict) -> str:
    """Show differences between two versions of a dispatch record."""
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
