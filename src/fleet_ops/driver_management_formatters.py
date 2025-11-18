"""Output formatters for driver management domain."""

import csv
import io
import json
from datetime import datetime


def format_driver(item: dict, verbose: bool = False) -> str:
    """Format a single driver record as a readable string."""
    item_id = item.get("id", "unknown")
    parts: list[str] = []
    parts.append(f"[{item_id[:8]}]")
    if item.get("license_number"):
        parts.append(f"license_number={item['license_number']}")
    if item.get("license_type"):
        parts.append(f"license_type={item['license_type']}")
    if item.get("name"):
        parts.append(f"name={item['name']}")
    if verbose:
        if item.get("phone"):
            parts.append(f"phone={item['phone']}")
        if item.get("license_class"):
            parts.append(f"license_class={item['license_class']}")
        if item.get("email"):
            parts.append(f"email={item['email']}")
        if item.get("experience_years"):
            parts.append(f"experience_years={item['experience_years']}")
    return " | ".join(parts)


def format_driver_table(items: list[dict], columns: list[str] | None = None) -> str:
    """Format a list of drivers as an ASCII table."""
    if not items:
        return "No drivers found."
    if columns is None:
        columns = ["license_number", "license_type", "name", "phone"]
    widths = {col: max(len(col), max(len(str(item.get(col, ""))) for item in items)) for col in columns}
    header = " | ".join(col.ljust(widths[col]) for col in columns)
    separator = "-+-".join("-" * widths[col] for col in columns)
    rows: list[str] = [header, separator]
    for item in items:
        row = " | ".join(str(item.get(col, "")).ljust(widths[col]) for col in columns)
        rows.append(row)
    return "\n".join(rows)


def format_driver_summary(items: list[dict]) -> str:
    """Generate a summary report of drivers."""
    if not items:
        return "No data available for summary."
    total = len(items)
    by_category: dict[str, int] = {}
    for item in items:
        cat = item.get("license_class", "unknown")
        by_category[cat] = by_category.get(cat, 0) + 1
    lines_out: list[str] = []
    lines_out.append("=== Drivers Summary ===")
    lines_out.append(f"Total records: {total}")
    lines_out.append("\nBy license_class:")
    for cat, count in sorted(by_category.items()):
        pct = (count / total) * 100 if total else 0
        lines_out.append(f"  {cat}: {count} ({pct:.1f}%)")
    numeric_values = [
        item.get("experience_years", 0) for item in items if isinstance(item.get("experience_years", 0), (int, float))
    ]
    if numeric_values:
        lines_out.append("\nexperience_years statistics:")
        lines_out.append(f"  Min: {min(numeric_values):.2f}")
        lines_out.append(f"  Max: {max(numeric_values):.2f}")
        lines_out.append(f"  Avg: {sum(numeric_values) / len(numeric_values):.2f}")
    return "\n".join(lines_out)


def driver_to_csv(items: list[dict], fields_list: list[str] | None = None) -> str:
    """Export drivers to CSV format."""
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


def driver_to_json_report(items: list[dict], include_meta: bool = True) -> str:
    """Export drivers as a JSON report with optional metadata."""
    report: dict = {}
    if include_meta:
        report["generated_at"] = datetime.utcnow().isoformat()
        report["total_count"] = len(items)
    report["data"] = items
    return json.dumps(report, indent=2, default=str)


def format_driver_compact(item: dict) -> str:
    """Single-line compact format for driver."""
    item_id = item.get("id", "?")[:8]
    primary = item.get("license_number", "?")
    status = item.get("driver_status", "?")
    return f"{item_id} {primary} [{status}]"


def format_driver_diff(old: dict, new: dict) -> str:
    """Show differences between two versions of a driver record."""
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
