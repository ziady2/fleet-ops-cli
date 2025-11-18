"""Output formatters for telematics domain."""

import csv
import io
import json
from datetime import datetime


def format_telematics_record(item: dict, verbose: bool = False) -> str:
    """Format a single telematics_record record as a readable string."""
    item_id = item.get("id", "unknown")
    parts: list[str] = []
    parts.append(f"[{item_id[:8]}]")
    if item.get("data_type"):
        parts.append(f"data_type={item['data_type']}")
    if item.get("device_id"):
        parts.append(f"device_id={item['device_id']}")
    if item.get("timestamp"):
        parts.append(f"timestamp={item['timestamp']}")
    if verbose:
        if item.get("vehicle_id"):
            parts.append(f"vehicle_id={item['vehicle_id']}")
        if item.get("engine_rpm"):
            parts.append(f"engine_rpm={item['engine_rpm']}")
        if item.get("coolant_temp"):
            parts.append(f"coolant_temp={item['coolant_temp']}")
        if item.get("fuel_level_pct"):
            parts.append(f"fuel_level_pct={item['fuel_level_pct']}")
    return " | ".join(parts)


def format_telematics_record_table(items: list[dict], columns: list[str] | None = None) -> str:
    """Format a list of telematics records as an ASCII table."""
    if not items:
        return "No telematics records found."
    if columns is None:
        columns = ["data_type", "device_id", "timestamp", "vehicle_id"]
    widths = {col: max(len(col), max(len(str(item.get(col, ""))) for item in items)) for col in columns}
    header = " | ".join(col.ljust(widths[col]) for col in columns)
    separator = "-+-".join("-" * widths[col] for col in columns)
    rows: list[str] = [header, separator]
    for item in items:
        row = " | ".join(str(item.get(col, "")).ljust(widths[col]) for col in columns)
        rows.append(row)
    return "\n".join(rows)


def format_telematics_record_summary(items: list[dict]) -> str:
    """Generate a summary report of telematics records."""
    if not items:
        return "No data available for summary."
    total = len(items)
    by_category: dict[str, int] = {}
    for item in items:
        cat = item.get("device_status", "unknown")
        by_category[cat] = by_category.get(cat, 0) + 1
    lines_out: list[str] = []
    lines_out.append("=== Telematics Records Summary ===")
    lines_out.append(f"Total records: {total}")
    lines_out.append("\nBy device_status:")
    for cat, count in sorted(by_category.items()):
        pct = (count / total) * 100 if total else 0
        lines_out.append(f"  {cat}: {count} ({pct:.1f}%)")
    numeric_values = [
        item.get("engine_rpm", 0) for item in items if isinstance(item.get("engine_rpm", 0), (int, float))
    ]
    if numeric_values:
        lines_out.append("\nengine_rpm statistics:")
        lines_out.append(f"  Min: {min(numeric_values):.2f}")
        lines_out.append(f"  Max: {max(numeric_values):.2f}")
        lines_out.append(f"  Avg: {sum(numeric_values) / len(numeric_values):.2f}")
    return "\n".join(lines_out)


def telematics_record_to_csv(items: list[dict], fields_list: list[str] | None = None) -> str:
    """Export telematics records to CSV format."""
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


def telematics_record_to_json_report(items: list[dict], include_meta: bool = True) -> str:
    """Export telematics records as a JSON report with optional metadata."""
    report: dict = {}
    if include_meta:
        report["generated_at"] = datetime.utcnow().isoformat()
        report["total_count"] = len(items)
    report["data"] = items
    return json.dumps(report, indent=2, default=str)


def format_telematics_record_compact(item: dict) -> str:
    """Single-line compact format for telematics_record."""
    item_id = item.get("id", "?")[:8]
    primary = item.get("data_type", "?")
    status = item.get("device_status", "?")
    return f"{item_id} {primary} [{status}]"


def format_telematics_record_diff(old: dict, new: dict) -> str:
    """Show differences between two versions of a telematics_record record."""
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
