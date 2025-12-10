"""Data export utilities for fleet operations."""

import csv
import io
import json
import os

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
    """Write exported content to a file with path traversal protection."""
    if ".." in file_path:
        raise ExportError("Path traversal detected in export path")
    normalized = os.path.normpath(file_path)
    try:
        with open(normalized, "w", encoding="utf-8") as f:
            f.write(content)
        return normalized
    except OSError as exc:
        raise ExportError(f"Failed to write export file: {exc}") from exc
