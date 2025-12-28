import os

import pytest

from fleet_ops.exceptions import ExportError
from fleet_ops.exporters import (
    export_to_csv,
    export_to_json,
    write_export_file,
)


class TestExporters:
    def test_csv_export(self):
        items = [{"name": "a", "value": 1}, {"name": "b", "value": 2}]
        csv_str = export_to_csv(items)
        assert "name" in csv_str
        assert "a" in csv_str

    def test_csv_export_with_fields(self):
        items = [{"name": "a", "extra": "x"}]
        csv_str = export_to_csv(items, fields=["name"])
        assert "name" in csv_str
        assert "extra" not in csv_str

    def test_csv_export_empty(self):
        with pytest.raises(ExportError, match="No data"):
            export_to_csv([])

    def test_json_export(self):
        items = [{"id": "1"}]
        result = export_to_json(items)
        assert '"id"' in result

    def test_json_export_compact(self):
        items = [{"id": "1"}]
        result = export_to_json(items, pretty=False)
        assert "\n" not in result

    def test_json_export_empty(self):
        with pytest.raises(ExportError, match="No data"):
            export_to_json([])

    def test_write_export_file(self, tmp_path):
        path = str(tmp_path / "out.csv")
        result = write_export_file("hello", path)
        assert result == path
        assert os.path.exists(path)

    def test_write_export_file_error(self):
        with pytest.raises(ExportError, match="Failed"):
            write_export_file("data", "/nonexistent/dir/file.csv")
