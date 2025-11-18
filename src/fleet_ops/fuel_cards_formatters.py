"""Output formatters for fuel cards domain."""

import csv
import io
import json
from datetime import datetime


def format_fuel_card(item: dict, verbose: bool = False) -> str:
    """Format a single fuel_card record as a readable string."""
    item_id = item.get("id", "unknown")
    parts: list[str] = []
    parts.append(f"[{item_id[:8]}]")
    if item.get("card_number"):
        parts.append(f"card_number={item['card_number']}")
    if item.get("driver_id"):
        parts.append(f"driver_id={item['driver_id']}")
    if item.get("provider"):
        parts.append(f"provider={item['provider']}")
    if verbose:
        if item.get("vehicle_id"):
            parts.append(f"vehicle_id={item['vehicle_id']}")
        if item.get("credit_limit"):
            parts.append(f"credit_limit={item['credit_limit']}")
        if item.get("current_balance"):
            parts.append(f"current_balance={item['current_balance']}")
        if item.get("assigned_driver"):
            parts.append(f"assigned_driver={item['assigned_driver']}")
    return " | ".join(parts)


def format_fuel_card_table(items: list[dict], columns: list[str] | None = None) -> str:
    """Format a list of fuel cards as an ASCII table."""
    if not items:
        return "No fuel cards found."
    if columns is None:
        columns = ["card_number", "driver_id", "provider", "vehicle_id"]
    widths = {col: max(len(col), max(len(str(item.get(col, ""))) for item in items)) for col in columns}
    header = " | ".join(col.ljust(widths[col]) for col in columns)
    separator = "-+-".join("-" * widths[col] for col in columns)
    rows: list[str] = [header, separator]
    for item in items:
        row = " | ".join(str(item.get(col, "")).ljust(widths[col]) for col in columns)
        rows.append(row)
    return "\n".join(rows)


def format_fuel_card_summary(items: list[dict]) -> str:
    """Generate a summary report of fuel cards."""
    if not items:
        return "No data available for summary."
    total = len(items)
    by_category: dict[str, int] = {}
    for item in items:
        cat = item.get("provider", "unknown")
        by_category[cat] = by_category.get(cat, 0) + 1
    lines_out: list[str] = []
    lines_out.append("=== Fuel Cards Summary ===")
    lines_out.append(f"Total records: {total}")
    lines_out.append("\nBy provider:")
    for cat, count in sorted(by_category.items()):
        pct = (count / total) * 100 if total else 0
        lines_out.append(f"  {cat}: {count} ({pct:.1f}%)")
    numeric_values = [
        item.get("current_balance", 0) for item in items if isinstance(item.get("current_balance", 0), (int, float))
    ]
    if numeric_values:
        lines_out.append("\ncurrent_balance statistics:")
        lines_out.append(f"  Min: {min(numeric_values):.2f}")
        lines_out.append(f"  Max: {max(numeric_values):.2f}")
        lines_out.append(f"  Avg: {sum(numeric_values) / len(numeric_values):.2f}")
    return "\n".join(lines_out)


def fuel_card_to_csv(items: list[dict], fields_list: list[str] | None = None) -> str:
    """Export fuel cards to CSV format."""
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


def fuel_card_to_json_report(items: list[dict], include_meta: bool = True) -> str:
    """Export fuel cards as a JSON report with optional metadata."""
    report: dict = {}
    if include_meta:
        report["generated_at"] = datetime.utcnow().isoformat()
        report["total_count"] = len(items)
    report["data"] = items
    return json.dumps(report, indent=2, default=str)


def format_fuel_card_compact(item: dict) -> str:
    """Single-line compact format for fuel_card."""
    item_id = item.get("id", "?")[:8]
    primary = item.get("card_number", "?")
    status = item.get("card_status", "?")
    return f"{item_id} {primary} [{status}]"


def format_fuel_card_diff(old: dict, new: dict) -> str:
    """Show differences between two versions of a fuel_card record."""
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
