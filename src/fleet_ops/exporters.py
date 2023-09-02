"""Data export utilities for fleet operations."""

import csv
import io
import json

from .exceptions import ExportError


def export_to_csv(items: list[dict], fields: list[str] | None = None) -> str:
    """Export a list of records to CSV format."""
    if not items:
        raise ExportError("No data to export")
    if fields is None:
        fields = list(items[0].keys())
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=fields, extrasaction="ignore")
    writer.writeheader()
    for item in items:
        writer.writerow(item)
    return output.getvalue()


def export_to_json(items: list[dict], pretty: bool = True) -> str:
    """Export a list of records to JSON format."""
    if not items:
        raise ExportError("No data to export")
    indent = 2 if pretty else None
    return json.dumps(items, indent=indent, default=str)


def write_export_file(content: str, file_path: str) -> str:
    """Write exported content to a file."""
    try:
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(content)
        return file_path
    except OSError as exc:
        raise ExportError(f"Failed to write export file: {exc}") from exc

