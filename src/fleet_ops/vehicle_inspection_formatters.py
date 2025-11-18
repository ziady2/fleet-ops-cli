"""Output formatters for vehicle inspection domain."""

import csv
import io
import json
from datetime import datetime


def format_inspection(item: dict, verbose: bool = False) -> str:
    """Format a single inspection record as a readable string."""
    item_id = item.get("id", "unknown")
    parts: list[str] = []
    parts.append(f"[{item_id[:8]}]")
    if item.get("inspection_date"):
        parts.append(f"inspection_date={item['inspection_date']}")
    if item.get("inspection_type"):
        parts.append(f"inspection_type={item['inspection_type']}")
    if item.get("inspector"):
        parts.append(f"inspector={item['inspector']}")
    if verbose:
        if item.get("vehicle_id"):
            parts.append(f"vehicle_id={item['vehicle_id']}")
        if item.get("inspector_name"):
            parts.append(f"inspector_name={item['inspector_name']}")
        if item.get("pass_fail"):
            parts.append(f"pass_fail={item['pass_fail']}")
        if item.get("defects_found"):
            parts.append(f"defects_found={item['defects_found']}")
    return " | ".join(parts)


def format_inspection_table(items: list[dict], columns: list[str] | None = None) -> str:
    """Format a list of inspections as an ASCII table."""
    if not items:
        return "No inspections found."
    if columns is None:
        columns = ["inspection_date", "inspection_type", "inspector", "vehicle_id"]
    widths = {col: max(len(col), max(len(str(item.get(col, ""))) for item in items)) for col in columns}
    header = " | ".join(col.ljust(widths[col]) for col in columns)
    separator = "-+-".join("-" * widths[col] for col in columns)
    rows: list[str] = [header, separator]
    for item in items:
        row = " | ".join(str(item.get(col, "")).ljust(widths[col]) for col in columns)
        rows.append(row)
    return "\n".join(rows)


def format_inspection_summary(items: list[dict]) -> str:
    """Generate a summary report of inspections."""
    if not items:
        return "No data available for summary."
    total = len(items)
    by_category: dict[str, int] = {}
    for item in items:
        cat = item.get("inspection_type", "unknown")
        by_category[cat] = by_category.get(cat, 0) + 1
    lines_out: list[str] = []
    lines_out.append("=== Inspections Summary ===")
    lines_out.append(f"Total records: {total}")
    lines_out.append("\nBy inspection_type:")
    for cat, count in sorted(by_category.items()):
        pct = (count / total) * 100 if total else 0
        lines_out.append(f"  {cat}: {count} ({pct:.1f}%)")
    numeric_values = [
        item.get("overall_score", 0) for item in items if isinstance(item.get("overall_score", 0), (int, float))
    ]
    if numeric_values:
        lines_out.append("\noverall_score statistics:")
        lines_out.append(f"  Min: {min(numeric_values):.2f}")
        lines_out.append(f"  Max: {max(numeric_values):.2f}")
        lines_out.append(f"  Avg: {sum(numeric_values) / len(numeric_values):.2f}")
    return "\n".join(lines_out)


def inspection_to_csv(items: list[dict], fields_list: list[str] | None = None) -> str:
    """Export inspections to CSV format."""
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


def inspection_to_json_report(items: list[dict], include_meta: bool = True) -> str:
    """Export inspections as a JSON report with optional metadata."""
    report: dict = {}
    if include_meta:
        report["generated_at"] = datetime.utcnow().isoformat()
        report["total_count"] = len(items)
    report["data"] = items
    return json.dumps(report, indent=2, default=str)


def format_inspection_compact(item: dict) -> str:
    """Single-line compact format for inspection."""
    item_id = item.get("id", "?")[:8]
    primary = item.get("inspection_date", "?")
    status = item.get("inspection_status", "?")
    return f"{item_id} {primary} [{status}]"


def format_inspection_diff(old: dict, new: dict) -> str:
    """Show differences between two versions of a inspection record."""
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
