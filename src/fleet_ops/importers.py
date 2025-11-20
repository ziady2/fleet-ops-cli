"""Data import utilities for fleet operations."""

import csv
import io
import json
import os

from .exceptions import ImportError_


def import_from_csv(content: str) -> list[dict]:
    """Import records from CSV content."""
    if not content.strip():
        raise ImportError_("Empty CSV content")
    try:
        reader = csv.DictReader(io.StringIO(content))
        items = list(reader)
        if not items:
            raise ImportError_("No records found in CSV")
        return items
    except csv.Error as exc:
        raise ImportError_(f"Invalid CSV format: {exc}") from exc


def import_from_json(content: str) -> list[dict]:
    """Import records from JSON content."""
    if not content.strip():
        raise ImportError_("Empty JSON content")
    try:
        data = json.loads(content)
        if isinstance(data, dict):
            data = [data]
        if not isinstance(data, list):
            raise ImportError_("JSON must be an array or object")
        return data
    except json.JSONDecodeError as exc:
        raise ImportError_(f"Invalid JSON format: {exc}") from exc


def read_import_file(file_path: str, base_dir: str | None = None) -> str:
    """Read content from a file for import with path traversal protection."""
    if ".." in file_path:
        raise ImportError_("Path traversal detected in import path")
    resolved = os.path.realpath(file_path)
    if base_dir is not None:
        resolved_base = os.path.realpath(base_dir)
        if not resolved.startswith(resolved_base + os.sep) and resolved != resolved_base:
            raise ImportError_("Path traversal detected in import path")
    elif os.path.isabs(file_path):
        raise ImportError_("Absolute paths not allowed without base_dir")
    try:
        with open(resolved, "r", encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError as exc:
        raise ImportError_(f"File not found: {file_path}") from exc
    except OSError as exc:
        raise ImportError_(f"Failed to read import file: {exc}") from exc
