"""Tests for data importers."""

import pytest

from fleet_ops.exceptions import ImportError_
from fleet_ops.importers import (
    import_from_csv,
    import_from_json,
    read_import_file,
)


class TestImportFromCsv:
    def test_basic_csv(self):
        csv_text = "name,age\nAlice,30\nBob,25"
        items = import_from_csv(csv_text)
        assert len(items) == 2
        assert items[0]["name"] == "Alice"
        assert items[1]["age"] == "25"

    def test_empty_csv(self):
        with pytest.raises(ImportError_, match="Empty"):
            import_from_csv("")


class TestImportFromJson:
    def test_basic_json(self):
        json_text = '[{"id": "1", "name": "test"}]'
        items = import_from_json(json_text)
        assert len(items) == 1
        assert items[0]["id"] == "1"

    def test_invalid_json(self):
        with pytest.raises(ImportError_):
            import_from_json("not json")


class TestReadImportFile:
    def test_read_file(self, tmp_path):
        f = tmp_path / "data.csv"
        f.write_text("name,age\nAlice,30")
        result = read_import_file(str(f), base_dir=str(tmp_path))
        assert "Alice" in result

    def test_path_traversal_blocked(self, tmp_path):
        malicious = str(tmp_path / ".." / ".." / "etc" / "passwd")
        with pytest.raises(ImportError_, match="Path traversal"):
            read_import_file(malicious, base_dir=str(tmp_path))

    def test_absolute_path_blocked(self):
        with pytest.raises(ImportError_, match="Absolute paths"):
            read_import_file("/etc/passwd")

    def test_realpath_traversal_blocked(self, tmp_path):
        base = tmp_path / "imports"
        base.mkdir()
        safe = base / "data.csv"
        safe.write_text("name\nAlice")
        result = read_import_file(str(safe), base_dir=str(base))
        assert "Alice" in result
        outside = tmp_path / "secret.txt"
        outside.write_text("secret")
        with pytest.raises(ImportError_, match="Path traversal"):
            read_import_file(str(outside), base_dir=str(base))

    def test_missing_file(self, tmp_path):
        with pytest.raises(ImportError_):
            read_import_file("nonexistent.csv", base_dir=str(tmp_path))
