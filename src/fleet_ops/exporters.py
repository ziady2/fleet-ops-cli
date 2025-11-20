"""Data export utilities for fleet operations."""

import csv
import io
import json
import os

from .constants import SUPPORTED_EXPORT_FORMATS
from .exceptions import ExportError


def validate_export_format(fmt: str) -> None:
    """Validate that the export format is supported."""
    if fmt not in SUPPORTED_EXPORT_FORMATS:
        raise ExportError(f"Unsupported export format: {fmt}. Supported: {SUPPORTED_EXPORT_FORMATS}")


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


def write_export_file(content: str, file_path: str, base_dir: str | None = None) -> str:
    """Write exported content to a file with path traversal protection."""
    if ".." in file_path:
        raise ExportError("Path traversal detected in export path")
    resolved = os.path.realpath(file_path)
    if base_dir is not None:
        resolved_base = os.path.realpath(base_dir)
        if not resolved.startswith(resolved_base + os.sep) and resolved != resolved_base:
            raise ExportError("Path traversal detected in export path")
    elif os.path.isabs(file_path):
        raise ExportError("Absolute paths not allowed without base_dir")
    try:
        with open(resolved, "w", encoding="utf-8") as f:
            f.write(content)
        return resolved
    except OSError as exc:
        raise ExportError(f"Failed to write export file: {exc}") from exc
