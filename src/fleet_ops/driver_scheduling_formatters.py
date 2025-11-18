"""Output formatters for driver scheduling domain."""

import csv
import io
import json
from datetime import datetime


def format_schedule(item: dict, verbose: bool = False) -> str:
    """Format a single schedule record as a readable string."""
    item_id = item.get("id", "unknown")
    parts: list[str] = []
    parts.append(f"[{item_id[:8]}]")
    if item.get("driver_id"):
        parts.append(f"driver_id={item['driver_id']}")
    if item.get("schedule_type"):
        parts.append(f"schedule_type={item['schedule_type']}")
    if item.get("shift_end"):
        parts.append(f"shift_end={item['shift_end']}")
    if verbose:
        if item.get("shift_start"):
            parts.append(f"shift_start={item['shift_start']}")
        if item.get("overtime_hours"):
            parts.append(f"overtime_hours={item['overtime_hours']}")
        if item.get("route_id"):
            parts.append(f"route_id={item['route_id']}")
    return " | ".join(parts)


def format_schedule_table(items: list[dict], columns: list[str] | None = None) -> str:
    """Format a list of schedules as an ASCII table."""
    if not items:
        return "No schedules found."
    if columns is None:
        columns = ["driver_id", "schedule_type", "shift_end", "shift_start"]
    widths = {col: max(len(col), max(len(str(item.get(col, ""))) for item in items)) for col in columns}
    header = " | ".join(col.ljust(widths[col]) for col in columns)
    separator = "-+-".join("-" * widths[col] for col in columns)
    rows: list[str] = [header, separator]
    for item in items:
        row = " | ".join(str(item.get(col, "")).ljust(widths[col]) for col in columns)
        rows.append(row)
    return "\n".join(rows)


def format_schedule_summary(items: list[dict]) -> str:
    """Generate a summary report of schedules."""
    if not items:
        return "No data available for summary."
    total = len(items)
    by_category: dict[str, int] = {}
    for item in items:
        cat = item.get("schedule_type", "unknown")
        by_category[cat] = by_category.get(cat, 0) + 1
    lines_out: list[str] = []
    lines_out.append("=== Schedules Summary ===")
    lines_out.append(f"Total records: {total}")
    lines_out.append("\nBy schedule_type:")
    for cat, count in sorted(by_category.items()):
        pct = (count / total) * 100 if total else 0
        lines_out.append(f"  {cat}: {count} ({pct:.1f}%)")
    numeric_values = [
        item.get("overtime_hours", 0) for item in items if isinstance(item.get("overtime_hours", 0), (int, float))
    ]
    if numeric_values:
        lines_out.append("\novertime_hours statistics:")
        lines_out.append(f"  Min: {min(numeric_values):.2f}")
        lines_out.append(f"  Max: {max(numeric_values):.2f}")
        lines_out.append(f"  Avg: {sum(numeric_values) / len(numeric_values):.2f}")
    return "\n".join(lines_out)


def schedule_to_csv(items: list[dict], fields_list: list[str] | None = None) -> str:
    """Export schedules to CSV format."""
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


def schedule_to_json_report(items: list[dict], include_meta: bool = True) -> str:
    """Export schedules as a JSON report with optional metadata."""
    report: dict = {}
    if include_meta:
        report["generated_at"] = datetime.utcnow().isoformat()
        report["total_count"] = len(items)
    report["data"] = items
    return json.dumps(report, indent=2, default=str)


def format_schedule_compact(item: dict) -> str:
    """Single-line compact format for schedule."""
    item_id = item.get("id", "?")[:8]
    primary = item.get("driver_id", "?")
    status = item.get("schedule_status", "?")
    return f"{item_id} {primary} [{status}]"


def format_schedule_diff(old: dict, new: dict) -> str:
    """Show differences between two versions of a schedule record."""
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
