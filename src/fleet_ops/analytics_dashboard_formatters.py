"""Output formatters for analytics dashboard domain."""

import csv
import io
import json
from datetime import datetime


def format_report(item: dict, verbose: bool = False) -> str:
    """Format a single report record as a readable string."""
    item_id = item.get("id", "unknown")
    parts: list[str] = []
    parts.append(f"[{item_id[:8]}]")
    if item.get("period_end"):
        parts.append(f"period_end={item['period_end']}")
    if item.get("period_start"):
        parts.append(f"period_start={item['period_start']}")
    if item.get("report_name"):
        parts.append(f"report_name={item['report_name']}")
    if verbose:
        if item.get("report_type"):
            parts.append(f"report_type={item['report_type']}")
        if item.get("period"):
            parts.append(f"period={item['period']}")
        if item.get("metric_count"):
            parts.append(f"metric_count={item['metric_count']}")
        if item.get("generated_by"):
            parts.append(f"generated_by={item['generated_by']}")
    return " | ".join(parts)


def format_report_table(items: list[dict], columns: list[str] | None = None) -> str:
    """Format a list of reports as an ASCII table."""
    if not items:
        return "No reports found."
    if columns is None:
        columns = ["period_end", "period_start", "report_name", "report_type"]
    widths = {col: max(len(col), max(len(str(item.get(col, ""))) for item in items)) for col in columns}
    header = " | ".join(col.ljust(widths[col]) for col in columns)
    separator = "-+-".join("-" * widths[col] for col in columns)
    rows: list[str] = [header, separator]
    for item in items:
        row = " | ".join(str(item.get(col, "")).ljust(widths[col]) for col in columns)
        rows.append(row)
    return "\n".join(rows)


def format_report_summary(items: list[dict]) -> str:
    """Generate a summary report of reports."""
    if not items:
        return "No data available for summary."
    total = len(items)
    by_category: dict[str, int] = {}
    for item in items:
        cat = item.get("report_type", "unknown")
        by_category[cat] = by_category.get(cat, 0) + 1
    lines_out: list[str] = []
    lines_out.append("=== Reports Summary ===")
    lines_out.append(f"Total records: {total}")
    lines_out.append("\nBy report_type:")
    for cat, count in sorted(by_category.items()):
        pct = (count / total) * 100 if total else 0
        lines_out.append(f"  {cat}: {count} ({pct:.1f}%)")
    numeric_values = [
        item.get("metric_count", 0) for item in items if isinstance(item.get("metric_count", 0), (int, float))
    ]
    if numeric_values:
        lines_out.append("\nmetric_count statistics:")
        lines_out.append(f"  Min: {min(numeric_values):.2f}")
        lines_out.append(f"  Max: {max(numeric_values):.2f}")
        lines_out.append(f"  Avg: {sum(numeric_values) / len(numeric_values):.2f}")
    return "\n".join(lines_out)


def report_to_csv(items: list[dict], fields_list: list[str] | None = None) -> str:
    """Export reports to CSV format."""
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


def report_to_json_report(items: list[dict], include_meta: bool = True) -> str:
    """Export reports as a JSON report with optional metadata."""
    report: dict = {}
    if include_meta:
        report["generated_at"] = datetime.utcnow().isoformat()
        report["total_count"] = len(items)
    report["data"] = items
    return json.dumps(report, indent=2, default=str)


def format_report_compact(item: dict) -> str:
    """Single-line compact format for report."""
    item_id = item.get("id", "?")[:8]
    primary = item.get("period_end", "?")
    status = item.get("report_status", "?")
    return f"{item_id} {primary} [{status}]"


def format_report_diff(old: dict, new: dict) -> str:
    """Show differences between two versions of a report record."""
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
