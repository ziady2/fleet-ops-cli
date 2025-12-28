import pytest

from fleet_ops.exceptions import ImportError_
from fleet_ops.importers import (
    import_from_csv,
    import_from_json,
    read_import_file,
)


class TestImporters:
    def test_csv_basic(self):
        content = "name,value\nalice,10\nbob,20\n"
        result = import_from_csv(content)
        assert len(result) == 2
        assert result[0]["name"] == "alice"

    def test_csv_empty(self):
        with pytest.raises(ImportError_, match="Empty CSV"):
            import_from_csv("   ")

    def test_csv_no_records(self):
        with pytest.raises(ImportError_, match="No records"):
            import_from_csv("name,value\n")

    def test_json_array(self):
        result = import_from_json('[{"id": 1}]')
        assert len(result) == 1

    def test_json_object(self):
        result = import_from_json('{"id": 1}')
        assert len(result) == 1

    def test_json_empty(self):
        with pytest.raises(ImportError_, match="Empty JSON"):
            import_from_json("")

    def test_json_invalid(self):
        with pytest.raises(ImportError_, match="Invalid JSON"):
            import_from_json("{bad}")

    def test_json_not_array_or_object(self):
        with pytest.raises(ImportError_, match="must be an array"):
            import_from_json('"just a string"')

    def test_read_import_file(self, tmp_path):
        p = tmp_path / "data.csv"
        p.write_text("a,b\n1,2\n", encoding="utf-8")
        content = read_import_file(str(p))
        assert "a,b" in content

    def test_read_import_file_not_found(self):
        with pytest.raises(ImportError_, match="File not found"):
            read_import_file("/nonexistent/file.csv")
