"""Output formatters for route planning domain."""

import csv
import io
import json
from datetime import datetime


def format_route(item: dict, verbose: bool = False) -> str:
    """Format a single route record as a readable string."""
    item_id = item.get("id", "unknown")
    parts: list[str] = []
    parts.append(f"[{item_id[:8]}]")
    if item.get("destination"):
        parts.append(f"destination={item['destination']}")
    if item.get("distance_km"):
        parts.append(f"distance_km={item['distance_km']}")
    if item.get("name"):
        parts.append(f"name={item['name']}")
    if verbose:
        if item.get("origin"):
            parts.append(f"origin={item['origin']}")
        if item.get("estimated_hours"):
            parts.append(f"estimated_hours={item['estimated_hours']}")
        if item.get("route_type"):
            parts.append(f"route_type={item['route_type']}")
        if item.get("waypoints"):
            parts.append(f"waypoints={item['waypoints']}")
    return " | ".join(parts)


def format_route_table(items: list[dict], columns: list[str] | None = None) -> str:
    """Format a list of routes as an ASCII table."""
    if not items:
        return "No routes found."
    if columns is None:
        columns = ["destination", "distance_km", "name", "origin"]
    widths = {col: max(len(col), max(len(str(item.get(col, ""))) for item in items)) for col in columns}
    header = " | ".join(col.ljust(widths[col]) for col in columns)
    separator = "-+-".join("-" * widths[col] for col in columns)
    rows: list[str] = [header, separator]
    for item in items:
        row = " | ".join(str(item.get(col, "")).ljust(widths[col]) for col in columns)
        rows.append(row)
    return "\n".join(rows)


def format_route_summary(items: list[dict]) -> str:
    """Generate a summary report of routes."""
    if not items:
        return "No data available for summary."
    total = len(items)
    by_category: dict[str, int] = {}
    for item in items:
        cat = item.get("route_type", "unknown")
        by_category[cat] = by_category.get(cat, 0) + 1
    lines_out: list[str] = []
    lines_out.append("=== Routes Summary ===")
    lines_out.append(f"Total records: {total}")
    lines_out.append("\nBy route_type:")
    for cat, count in sorted(by_category.items()):
        pct = (count / total) * 100 if total else 0
        lines_out.append(f"  {cat}: {count} ({pct:.1f}%)")
    numeric_values = [
        item.get("distance_km", 0) for item in items if isinstance(item.get("distance_km", 0), (int, float))
    ]
    if numeric_values:
        lines_out.append("\ndistance_km statistics:")
        lines_out.append(f"  Min: {min(numeric_values):.2f}")
        lines_out.append(f"  Max: {max(numeric_values):.2f}")
        lines_out.append(f"  Avg: {sum(numeric_values) / len(numeric_values):.2f}")
    return "\n".join(lines_out)


def route_to_csv(items: list[dict], fields_list: list[str] | None = None) -> str:
    """Export routes to CSV format."""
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


def route_to_json_report(items: list[dict], include_meta: bool = True) -> str:
    """Export routes as a JSON report with optional metadata."""
    report: dict = {}
    if include_meta:
        report["generated_at"] = datetime.utcnow().isoformat()
        report["total_count"] = len(items)
    report["data"] = items
    return json.dumps(report, indent=2, default=str)


def format_route_compact(item: dict) -> str:
    """Single-line compact format for route."""
    item_id = item.get("id", "?")[:8]
    primary = item.get("destination", "?")
    status = item.get("route_status", "?")
    return f"{item_id} {primary} [{status}]"


def format_route_diff(old: dict, new: dict) -> str:
    """Show differences between two versions of a route record."""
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
