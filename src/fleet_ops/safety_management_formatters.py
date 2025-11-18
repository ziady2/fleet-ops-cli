"""Output formatters for safety management domain."""

import csv
import io
import json
from datetime import datetime


def format_safety_record(item: dict, verbose: bool = False) -> str:
    """Format a single safety_record record as a readable string."""
    item_id = item.get("id", "unknown")
    parts: list[str] = []
    parts.append(f"[{item_id[:8]}]")
    if item.get("date"):
        parts.append(f"date={item['date']}")
    if item.get("incident_type"):
        parts.append(f"incident_type={item['incident_type']}")
    if item.get("location"):
        parts.append(f"location={item['location']}")
    if verbose:
        if item.get("severity"):
            parts.append(f"severity={item['severity']}")
        if item.get("affected_persons"):
            parts.append(f"affected_persons={item['affected_persons']}")
        if item.get("corrective_action"):
            parts.append(f"corrective_action={item['corrective_action']}")
        if item.get("investigator"):
            parts.append(f"investigator={item['investigator']}")
    return " | ".join(parts)


def format_safety_record_table(items: list[dict], columns: list[str] | None = None) -> str:
    """Format a list of safety records as an ASCII table."""
    if not items:
        return "No safety records found."
    if columns is None:
        columns = ["date", "incident_type", "location", "severity"]
    widths = {col: max(len(col), max(len(str(item.get(col, ""))) for item in items)) for col in columns}
    header = " | ".join(col.ljust(widths[col]) for col in columns)
    separator = "-+-".join("-" * widths[col] for col in columns)
    rows: list[str] = [header, separator]
    for item in items:
        row = " | ".join(str(item.get(col, "")).ljust(widths[col]) for col in columns)
        rows.append(row)
    return "\n".join(rows)


def format_safety_record_summary(items: list[dict]) -> str:
    """Generate a summary report of safety records."""
    if not items:
        return "No data available for summary."
    total = len(items)
    by_category: dict[str, int] = {}
    for item in items:
        cat = item.get("incident_type", "unknown")
        by_category[cat] = by_category.get(cat, 0) + 1
    lines_out: list[str] = []
    lines_out.append("=== Safety Records Summary ===")
    lines_out.append(f"Total records: {total}")
    lines_out.append("\nBy incident_type:")
    for cat, count in sorted(by_category.items()):
        pct = (count / total) * 100 if total else 0
        lines_out.append(f"  {cat}: {count} ({pct:.1f}%)")
    numeric_values = [
        item.get("affected_persons", 0) for item in items if isinstance(item.get("affected_persons", 0), (int, float))
    ]
    if numeric_values:
        lines_out.append("\naffected_persons statistics:")
        lines_out.append(f"  Min: {min(numeric_values):.2f}")
        lines_out.append(f"  Max: {max(numeric_values):.2f}")
        lines_out.append(f"  Avg: {sum(numeric_values) / len(numeric_values):.2f}")
    return "\n".join(lines_out)


def safety_record_to_csv(items: list[dict], fields_list: list[str] | None = None) -> str:
    """Export safety records to CSV format."""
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


def safety_record_to_json_report(items: list[dict], include_meta: bool = True) -> str:
    """Export safety records as a JSON report with optional metadata."""
    report: dict = {}
    if include_meta:
        report["generated_at"] = datetime.utcnow().isoformat()
        report["total_count"] = len(items)
    report["data"] = items
    return json.dumps(report, indent=2, default=str)


def format_safety_record_compact(item: dict) -> str:
    """Single-line compact format for safety_record."""
    item_id = item.get("id", "?")[:8]
    primary = item.get("date", "?")
    status = item.get("investigation_status", "?")
    return f"{item_id} {primary} [{status}]"


def format_safety_record_diff(old: dict, new: dict) -> str:
    """Show differences between two versions of a safety_record record."""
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
