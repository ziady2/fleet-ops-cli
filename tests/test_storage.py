import json
import os

import pytest

from fleet_ops.exceptions import StorageError
from fleet_ops.storage import Storage


class TestStorage:
    def test_load_nonexistent(self, tmp_path):
        s = Storage(str(tmp_path / "data"))
        assert s.load("missing") == []

    def test_save_and_load(self, tmp_path):
        s = Storage(str(tmp_path / "data"))
        s.save("items", [{"id": "1", "name": "test"}])
        loaded = s.load("items")
        assert len(loaded) == 1
        assert loaded[0]["name"] == "test"

    def test_save_not_list(self, tmp_path):
        s = Storage(str(tmp_path / "data"))
        with pytest.raises(StorageError, match="must be a list"):
            s.save("items", {"bad": True})

    def test_load_corrupt_json(self, tmp_path):
        s = Storage(str(tmp_path / "data"))
        path = s._file_path("bad")
        with open(path, "w") as f:
            f.write("{not valid json")
        with pytest.raises(StorageError, match="Corrupt"):
            s.load("bad")

    def test_load_not_list(self, tmp_path):
        s = Storage(str(tmp_path / "data"))
        path = s._file_path("obj")
        with open(path, "w") as f:
            json.dump({"key": "val"}, f)
        with pytest.raises(StorageError, match="not a list"):
            s.load("obj")

    def test_exists(self, tmp_path):
        s = Storage(str(tmp_path / "data"))
        assert s.exists("nope") is False
        s.save("items", [])
        assert s.exists("items") is True

    def test_delete_collection(self, tmp_path):
        s = Storage(str(tmp_path / "data"))
        s.save("items", [{"id": "1"}])
        assert s.delete_collection("items") is True
        assert s.delete_collection("items") is False

    def test_list_collections(self, tmp_path):
        s = Storage(str(tmp_path / "data"))
        s.save("alpha", [])
        s.save("beta", [])
        cols = s.list_collections()
        assert "alpha" in cols
        assert "beta" in cols

    def test_list_collections_no_dir(self, tmp_path):
        s = Storage(str(tmp_path / "nonexistent"))
        os.rmdir(str(tmp_path / "nonexistent"))
        assert s.list_collections() == []

    def test_file_path_generation(self, tmp_path):
        s = Storage(str(tmp_path / "data"))
        path = s._file_path("test_collection")
        assert path.endswith(".json")
