"""Tests for data exporters."""

import os

import pytest

from fleet_ops.exceptions import ExportError
from fleet_ops.exporters import (
    export_to_csv,
    export_to_json,
    write_export_file,
)


class TestExportToCsv:
    def test_basic_export(self):
        items = [{"name": "Alice", "age": 30}, {"name": "Bob", "age": 25}]
        result = export_to_csv(items)
        assert "name,age" in result
        assert "Alice,30" in result
        assert "Bob,25" in result

    def test_empty_raises(self):
        with pytest.raises(ExportError, match="No data"):
            export_to_csv([])

    def test_custom_fields(self):
        items = [{"name": "Alice", "age": 30, "extra": "x"}]
        result = export_to_csv(items, fields=["name"])
        assert "name" in result
        assert "age" not in result


class TestExportToJson:
    def test_basic_export(self):
        items = [{"id": "1", "name": "test"}]
        result = export_to_json(items)
        assert '"id": "1"' in result
        assert '"name": "test"' in result

    def test_empty_raises(self):
        with pytest.raises(ExportError, match="No data"):
            export_to_json([])

    def test_compact_json(self):
        items = [{"id": "1"}]
        result = export_to_json(items, pretty=False)
        assert "\n" not in result


class TestWriteExportFile:
    def test_write_file(self, tmp_path):
        out = str(tmp_path / "out.json")
        result = write_export_file("hello", out, base_dir=str(tmp_path))
        assert os.path.exists(result)
        with open(result, "r") as f:
            assert f.read() == "hello"

    def test_path_traversal_blocked(self, tmp_path):
        malicious = str(tmp_path / ".." / ".." / "etc" / "passwd")
        with pytest.raises(ExportError, match="Path traversal"):
            write_export_file("evil", malicious, base_dir=str(tmp_path))

    def test_absolute_path_blocked(self):
        with pytest.raises(ExportError, match="Absolute paths"):
            write_export_file("data", "/etc/passwd")

    def test_realpath_traversal_blocked(self, tmp_path):
        base = str(tmp_path / "exports")
        os.makedirs(base, exist_ok=True)
        escaped = os.path.join(base, "safe.txt")
        result = write_export_file("ok", escaped, base_dir=base)
        assert os.path.exists(result)
        outside = str(tmp_path / "secret.txt")
        with pytest.raises(ExportError, match="Path traversal"):
            write_export_file("evil", outside, base_dir=base)
